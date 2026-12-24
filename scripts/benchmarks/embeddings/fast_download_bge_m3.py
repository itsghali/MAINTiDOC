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
TARGET = str(MODEL_ROOT / "embeddings/bge-m3/pytorch_model.bin")
TOTAL_SIZE = 2271145830
NUM_WORKERS = 16

def download_range(start, end, worker_id, target_file):
    req = urllib.request.Request(
        URL,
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
                if len(data) != (end - start + 1):
                    raise ValueError(f"Worker {worker_id}: read {len(data)} != expected {end - start + 1}")
                with open(target_file, "r+b") as f:
                    f.seek(start)
                    f.write(data)
                return len(data)
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(1 + attempt)

def main():
    print(f"Starting fast multithreaded download of {TOTAL_SIZE / (1024*1024):.2f} MB with {NUM_WORKERS} workers...")
    t0 = time.time()
    
    # Pre-allocate file
    if os.path.exists(TARGET):
        if os.path.getsize(TARGET) == TOTAL_SIZE:
            print(f"File already complete! Size: {TOTAL_SIZE}")
            return
        os.remove(TARGET)
        
    with open(TARGET, "wb") as f:
        f.seek(TOTAL_SIZE - 1)
        f.write(b"\0")
        
    chunk_size = (TOTAL_SIZE + NUM_WORKERS - 1) // NUM_WORKERS
    ranges = []
    for i in range(NUM_WORKERS):
        start = i * chunk_size
        end = min((i + 1) * chunk_size - 1, TOTAL_SIZE - 1)
        if start <= end:
            ranges.append((start, end, i))
            
    print(f"Created {len(ranges)} range tasks (~{chunk_size / (1024*1024):.1f} MB each).")
    
    completed_bytes = 0
    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {executor.submit(download_range, r[0], r[1], r[2], TARGET): r for r in ranges}
        for future in as_completed(futures):
            res = future.result()
            completed_bytes += res
            elapsed = time.time() - t0
            pct = 100.0 * completed_bytes / TOTAL_SIZE
            mb_s = (completed_bytes / (1024 * 1024)) / max(elapsed, 0.01)
            print(f"Progress: {completed_bytes / (1024*1024):.1f}/{TOTAL_SIZE / (1024*1024):.1f} MB ({pct:.1f}%) in {elapsed:.1f}s @ {mb_s:.2f} MB/s", flush=True)

    print(f"\nDownload finished in {time.time() - t0:.1f}s! Final size: {os.path.getsize(TARGET)} bytes.")

if __name__ == "__main__":
    main()

