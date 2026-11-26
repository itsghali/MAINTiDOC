import paddle

print("Paddle version:", paddle.__version__)
print("is_compiled_with_cuda:", paddle.is_compiled_with_cuda())
if paddle.is_compiled_with_cuda():
    print("Device count:", paddle.device.cuda.device_count())
    print("Current device:", paddle.device.get_device())
else:
    print("CUDA is NOT available in this paddle build.")

