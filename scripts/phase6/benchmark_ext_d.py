"""Measure a single EXT-D extraction in a fresh, bounded worker process."""

import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep


def worker(args):
    from maintidoc.ingestion.job_guard import install_job_guard
    from maintidoc.ingestion.model import Config, canonical, digest
    from maintidoc.ingestion.worker import extract

    config = Config(optimized_extraction=args.optimized)
    if not install_job_guard(config.job_memory_bytes) and args.workers != 1:
        raise RuntimeError("Parallel benchmark requires the Windows job resource guard")
    result = extract(args.pdf, config, cpu_workers=args.workers, reuse_ocr=args.optimized)
    hashes = {name: digest(base64.b64decode(value, validate=True))
              for name, value in result["artifacts"].items()}
    assert all(hashes[item["asset"]] == item["asset_sha256"] for item in result["elements"])
    assert all(hashes[proposal["artifact_name"]] == proposal["artifact_sha256"]
               for item in result["elements"] for proposal in item.get("vector_candidates", ()))
    pages = len(result["pages"])
    print(canonical(dict(extraction=result["extraction"], pages=pages,
                         pages_per_second=pages / result["extraction"]["seconds"],
                         elements=len(result["elements"]), artifacts=len(hashes),
                         ocr_lines=sum(item["extraction_method"] == "doctr"
                                       for item in result["elements"]),
                         content_sha256=digest(canonical([
                             result["pages"], result["elements"], hashes, result["warnings"],
                         ]).encode("utf-8")))))


def controller(args):
    import psutil

    with args.output.open("x", encoding="utf-8") as output:
        runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
        environment = dict(os.environ, PYTHONPATH=os.pathsep.join(
            (str(args.source_root.resolve()), runtime["worker_pythonpath"])
        ), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        command = [runtime["worker_python"], str(Path(__file__).resolve()), str(args.pdf.resolve()),
                   str(args.output), "--workers", str(args.workers), "--worker"]
        if args.optimized:
            command.append("--optimized")
        started = monotonic()
        rss_peak = gpu_peak = samples = 0
        with subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, text=True,
                              encoding="utf-8") as child:
            process = psutil.Process(child.pid)
            while child.poll() is None:
                try:
                    processes = [process, *process.children(recursive=True)]
                    rss_peak = max(rss_peak, sum(item.memory_info().rss for item in processes))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                try:
                    gpu = subprocess.check_output(
                        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                        text=True, timeout=3
                    )
                    gpu_peak = max(gpu_peak, int(gpu.splitlines()[0]))
                except (OSError, ValueError, IndexError, subprocess.SubprocessError):
                    pass
                samples += 1
                if monotonic() - started > 330:
                    child.kill()
                    break
                sleep(0.25)
            stdout, _ = child.communicate()
        record = dict(seconds=monotonic() - started, exit_code=child.returncode,
                      source_sha256=sha256(args.pdf.read_bytes()).hexdigest(),
                      source_root=str(args.source_root.resolve()), workers=args.workers,
                      optimized=args.optimized, peak_sampled_rss_bytes=rss_peak,
                      peak_sampled_gpu_mib=gpu_peak or None, resource_samples=samples)
        if not child.returncode:
            record.update(json.loads(stdout))
        json.dump(record, output, indent=2)
        return child.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-root", type=Path, default=Path("src"))
    parser.add_argument("--runtime", type=Path, default=Path("data/phase1/s1/environment.json"))
    parser.add_argument("--workers", type=int, choices=(1, 2, 4), default=1)
    parser.add_argument("--optimized", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    arguments = parser.parse_args()
    sys.exit(worker(arguments) if arguments.worker else controller(arguments))
