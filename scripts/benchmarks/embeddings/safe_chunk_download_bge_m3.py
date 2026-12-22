import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://huggingface.co/BAAI/bge-m3/resolve/main/pytorch_model.bin"
TARGET_DIR = str(MODEL_ROOT / "embeddings/bge-m3")
FINAL_FILE = os.path.join(TARGET_DIR, "pytorch_model.bin")
TOTAL_SIZE = 2271145830
NUM_WORKERS = 16

def download_chunk(part_idx, start, end):
    part_path = os.path.join(TARGET_DIR, f"part_{part_idx:02d}.tmp")
    expected_len = end - start + 1
    if os.path.exists(part_path) and os.path.getsize(part_path) == expected_len:
        print(f"Part {part_idx} already downloaded ({expected_len} bytes).")
        return part_idx, part_path

    req = urllib.request.Request(
        URL,
        headers={"Range": f"bytes={start}-{end}", "User-Agent": "Mozilla/5.0"}
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=40) as resp, open(part_path, "wb") as f:
                bytes_written = 0
                while True:
                    buf = resp.read(1024 * 1024)
                    if not buf:
                        break
                    f.write(buf)
                    bytes_written += len(buf)
            if bytes_written != expected_len:
                raise ValueError(f"Part {part_idx} mismatch: {bytes_written} != {expected_len}")
            print(f"Part {part_idx:02d} complete: {expected_len / (1024*1024):.1f} MB", flush=True)
            return part_idx, part_path
        except Exception as e:
            if attempt == 4:
                raise e
            time.sleep(1 + attempt)

def main():
    print(f"Starting chunked download for BGE-M3 ({TOTAL_SIZE / (1024*1024):.2f} MB)...")
    t0 = time.time()
    chunk_size = (TOTAL_SIZE + NUM_WORKERS - 1) // NUM_WORKERS
    tasks = []
    for i in range(NUM_WORKERS):
        start = i * chunk_size
        end = min((i + 1) * chunk_size - 1, TOTAL_SIZE - 1)
        if start <= end:
            tasks.append((i, start, end))

    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = [executor.submit(download_chunk, t[0], t[1], t[2]) for t in tasks]
        for f in as_completed(futures):
            f.result()

    print("\nAll parts downloaded! Concatenating parts into final file...")
    if os.path.exists(FINAL_FILE):
        os.remove(FINAL_FILE)

    with open(FINAL_FILE, "wb") as outfile:
        for i in range(len(tasks)):
            part_path = os.path.join(TARGET_DIR, f"part_{i:02d}.tmp")
            with open(part_path, "rb") as infile:
                while True:
                    data = infile.read(4 * 1024 * 1024)
                    if not data:
                        break
                    outfile.write(data)
            os.remove(part_path)

    elapsed = time.time() - t0
    final_size = os.path.getsize(FINAL_FILE)
    print(f"Done in {elapsed:.1f}s! Final size: {final_size} bytes ({final_size / (1024*1024):.2f} MB)")
    assert final_size == TOTAL_SIZE, f"Size mismatch: {final_size} != {TOTAL_SIZE}"

if __name__ == "__main__":
    main()

