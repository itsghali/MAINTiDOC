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

BASE_TARGET_DIR = str(MODEL_ROOT / "visual_encoders")

MODELS_CONFIG = [
    {
        "name": "clip-vit-base-patch32",
        "repo": "openai/clip-vit-base-patch32",
        "files": [
            "config.json",
            "preprocessor_config.json",
            "tokenizer_config.json",
            "vocab.json",
            "merges.txt",
            "special_tokens_map.json",
            "tokenizer.json",
            "pytorch_model.bin"
        ]
    },
    {
        "name": "siglip-base-patch16-256",
        "repo": "google/siglip-base-patch16-256",
        "files": [
            "config.json",
            "preprocessor_config.json",
            "tokenizer_config.json",
            "spiece.model",
            "special_tokens_map.json",
            "tokenizer.json",
            "model.safetensors"
        ]
    },
    {
        "name": "siglip-base-patch16-384",
        "repo": "google/siglip-base-patch16-384",
        "files": [
            "config.json",
            "preprocessor_config.json",
            "tokenizer_config.json",
            "spiece.model",
            "special_tokens_map.json",
            "tokenizer.json",
            "model.safetensors"
        ]
    }
]

def get_file_size(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return int(resp.headers.get("Content-Length", 0))
    except Exception as e:
        print(f"Error checking HEAD for {url}: {e}")
        return 0

def download_range(url, start, end, worker_id, target_file):
    req = urllib.request.Request(
        url,
        headers={
            "Range": f"bytes={start}-{end}",
            "User-Agent": "Mozilla/5.0"
        }
    )
    max_retries = 5
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
                expected = end - start + 1
                if len(data) != expected:
                    raise ValueError(f"Worker {worker_id}: read {len(data)} != expected {expected}")
                with open(target_file, "r+b") as f:
                    f.seek(start)
                    f.write(data)
                return len(data)
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(1 + attempt)

def download_file_multithreaded(url, target_path, num_workers=8):
    total_size = get_file_size(url)
    if total_size == 0:
        # Fallback to single thread
        print(f"Downloading {os.path.basename(target_path)} via single thread...")
        urllib.request.urlretrieve(url, target_path)
        return

    if os.path.exists(target_path) and os.path.getsize(target_path) == total_size:
        print(f"File already complete: {os.path.basename(target_path)} ({total_size/(1024*1024):.1f} MB)")
        return

    print(f"Downloading {os.path.basename(target_path)} ({total_size/(1024*1024):.1f} MB) with {num_workers} workers...")
    t0 = time.time()
    
    with open(target_path, "wb") as f:
        f.seek(total_size - 1)
        f.write(b"\0")

    chunk_size = (total_size + num_workers - 1) // num_workers
    ranges = []
    for i in range(num_workers):
        start = i * chunk_size
        end = min((i + 1) * chunk_size - 1, total_size - 1)
        if start <= end:
            ranges.append((start, end, i))

    completed_bytes = 0
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = {executor.submit(download_range, url, r[0], r[1], r[2], target_path): r for r in ranges}
        for future in as_completed(futures):
            res = future.result()
            completed_bytes += res
            elapsed = time.time() - t0
            pct = 100.0 * completed_bytes / total_size
            mb_s = (completed_bytes / (1024 * 1024)) / max(elapsed, 0.01)
            print(f"  [{os.path.basename(target_path)}] {completed_bytes / (1024*1024):.1f}/{total_size / (1024*1024):.1f} MB ({pct:.1f}%) @ {mb_s:.2f} MB/s", end="\r", flush=True)

    print(f"\n  Done {os.path.basename(target_path)} in {time.time() - t0:.1f}s")

def download_model(model_cfg):
    name = model_cfg["name"]
    repo = model_cfg["repo"]
    target_dir = os.path.join(BASE_TARGET_DIR, name)
    os.makedirs(target_dir, exist_ok=True)
    print(f"\n==========================================")
    print(f"Downloading model {name} from {repo}")
    print(f"Target directory: {target_dir}")
    print(f"==========================================")
    
    for filename in model_cfg["files"]:
        url = f"https://huggingface.co/https://huggingface.co/{repo}".replace("https://huggingface.co/https://huggingface.co/", "https://huggingface.co/") + f"/resolve/main/{filename}"
        target_path = os.path.join(target_dir, filename)
        
        if filename.endswith(".safetensors") or filename.endswith(".bin"):
            download_file_multithreaded(url, target_path, num_workers=12)
        else:
            if os.path.exists(target_path) and os.path.getsize(target_path) > 0:
                print(f"File exists: {filename}")
                continue
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    with open(target_path, "wb") as f:
                        f.write(resp.read())
                print(f"Downloaded metadata: {filename}")
            except Exception as e:
                print(f"Error downloading {filename}: {e}")

def main():
    for model_cfg in MODELS_CONFIG:
        download_model(model_cfg)
    print("\nAll downloads complete!")

if __name__ == "__main__":
    main()

