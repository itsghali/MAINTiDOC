import subprocess
import sys

print("Installing paddlepaddle-gpu in container...")
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "paddlepaddle"], check=True)
subprocess.run(["uv", "pip", "install", "paddlepaddle-gpu==2.6.2"], check=True)

import paddle
print("Paddle version:", paddle.__version__)
print("is_compiled_with_cuda:", paddle.is_compiled_with_cuda())
if paddle.is_compiled_with_cuda():
    print("Device count:", paddle.device.cuda.device_count())
    print("Current device:", paddle.device.get_device())

