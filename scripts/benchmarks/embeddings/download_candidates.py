import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
from huggingface_hub import snapshot_download

MODELS = [
    {
        "repo_id": "BAAI/bge-m3",
        "local_dir": str(MODEL_ROOT / "embeddings/bge-m3"),
        "allow_patterns": ["*.safetensors", "*.json", "*.txt", "*.model", "*tokenizer*", "1_Pooling/*", "special_tokens_map.json"]
    },
    {
        "repo_id": "intfloat/multilingual-e5-base",
        "local_dir": str(MODEL_ROOT / "embeddings/multilingual-e5-base"),
        "allow_patterns": ["*.safetensors", "*.json", "*.txt", "*.model", "*tokenizer*", "1_Pooling/*", "special_tokens_map.json"]
    },
    {
        "repo_id": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
        "local_dir": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-mpnet-base-v2"),
        "allow_patterns": ["*.safetensors", "*.json", "*.txt", "*.model", "*tokenizer*", "1_Pooling/*", "special_tokens_map.json"]
    }
]

IGNORE_PATTERNS = ["*.onnx", "*.bin", "*.h5", "*.msgpack", "*.ot", "openvino/*", "onnx/*", "rust/*", "tf_model*"]

def main():
    print(f"Starting download of candidate embedding models to {MODEL_ROOT / 'embeddings'}...")
    for m in MODELS:
        repo_id = m["repo_id"]
        local_dir = m["local_dir"]
        print(f"\n--- Downloading {repo_id} to {local_dir} ---")
        os.makedirs(local_dir, exist_ok=True)
        try:
            snapshot_download(
                repo_id=repo_id,
                local_dir=local_dir,
                allow_patterns=m["allow_patterns"],
                ignore_patterns=IGNORE_PATTERNS
            )
            print(f"Successfully downloaded {repo_id}!")
        except Exception as e:
            print(f"Error downloading {repo_id}: {e}")

if __name__ == "__main__":
    main()

