import torch
print(f"PyTorch版本: {torch.__version__}")
print(f"CUDA是否可用: {torch.cuda.is_available()}")
print(f"CUDA版本: {torch.version.cuda if torch.cuda.is_available() else 'None'}")
print(f"GPU数量: {torch.cuda.device_count() if torch.cuda.is_available() else 0}")
# 检查显卡驱动
if hasattr(torch.cuda, 'is_built'):
    print(f"PyTorch内置CUDA: {torch.cuda.is_built()}")