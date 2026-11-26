import time
import paddle
from paddleocr import PaddleOCR

print("Paddle version:", paddle.__version__)
print("is_compiled_with_cuda:", paddle.is_compiled_with_cuda())
print("Current device:", paddle.device.get_device())

t0 = time.perf_counter()
ocr = PaddleOCR(use_angle_cls=True, lang='fr', use_gpu=True, show_log=False)
t_init = (time.perf_counter() - t0) * 1000.0
print(f"PaddleOCR initialized on GPU in {t_init:.1f} ms")

# Test 1 page inference
img_path = "data/benchmarks/ocr/rendered/san_page_01_clean.png"
t_infer = time.perf_counter()
res = ocr.ocr(img_path, cls=True)
t_infer = (time.perf_counter() - t_infer) * 1000.0

detected_lines = len(res[0]) if res and res[0] else 0
print(f"Detected lines: {detected_lines} in {t_infer:.1f} ms on GPU")

# Check memory
mem_info = paddle.device.cuda.memory_allocated(0) / (1024 * 1024)
max_mem_info = paddle.device.cuda.max_memory_allocated(0) / (1024 * 1024)
print(f"Allocated VRAM: {mem_info:.1f} MB, Peak VRAM: {max_mem_info:.1f} MB")

