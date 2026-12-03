import os

os.environ["TORCHAUDIO_USE_TORCHCODEC"] = "0"
import torch
import torch.nn as nn
import torch.nn.functional as F


# -----------------------------------------------------------------------------
# 注意力模块（SE Block）：保持和原模型一致
# -----------------------------------------------------------------------------
class SEBlock(nn.Module):
    def __init__(self, channel, reduction=16):
        super().__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Sequential(
            nn.Linear(channel, channel // reduction),
            nn.ReLU(inplace=True),
            nn.Linear(channel // reduction, channel),
            nn.Sigmoid()
        )

    def forward(self, x):
        b, c, _, _ = x.size()
        y = self.avg_pool(x).view(b, c)
        y = self.fc(y).view(b, c, 1, 1)
        return x * y.expand_as(x)


# -----------------------------------------------------------------------------
# 轻量化AlexNet（完全兼容原权重，仅新增类别权重校准）
# -----------------------------------------------------------------------------
class LightweightAlexNet(nn.Module):
    """
    完全兼容原权重的版本，仅新增类别权重校准解决metal偏向问题
    """

    def __init__(self, num_classes=10, input_channels=1, mfcc_dim=40, class_weights=None):
        super(LightweightAlexNet, self).__init__()

        # 类别权重校准（解决metal偏向）- 新增功能
        if class_weights is None:
            # 默认降低metal类别的权重（索引6），提升pop等类别的权重
            self.class_weights = torch.ones(num_classes)
            self.class_weights[6] = 0.5  # metal类别权重减半
            self.class_weights[7] = 1.2  # pop类别权重提升20%
        else:
            self.class_weights = torch.tensor(class_weights, dtype=torch.float32)

        # 完全保留原模型结构（确保权重匹配）
        self.features = nn.Sequential(
            # 第一层：Conv+BN+ReLU+Pool + SE注意力（原结构）
            nn.Conv2d(input_channels, 64, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            SEBlock(64),

            # 第二层：Conv+BN+ReLU+Pool + SE注意力（原结构）
            nn.Conv2d(64, 192, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(192),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2, padding=1),
            SEBlock(192),

            # 第三层：Conv+BN+ReLU（原结构）
            nn.Conv2d(192, 384, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(384),
            nn.ReLU(inplace=True),

            # 第四层：Conv+BN+ReLU（原结构）
            nn.Conv2d(384, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),

            # 第五层：Conv+BN+ReLU+Pool + SE注意力（原结构）
            nn.Conv2d(256, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            SEBlock(256)
        )

        # 动态计算全连接层输入维度（原逻辑）
        with torch.no_grad():
            # 生成dummy输入模拟MFCC特征维度 (batch, channel, mfcc_dim, time_frames)
            dummy = torch.randn(1, input_channels, mfcc_dim, 216).to(self._get_device())
            feat = self.features(dummy)
            self.flatten_dim = feat.numel() // feat.shape[0]

        # 分类器：完全保留原结构（确保权重匹配）
        self.classifier = nn.Sequential(
            nn.Linear(self.flatten_dim, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.2),  # 低Dropout率，保留更多特征

            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.3),

            nn.Linear(256, num_classes)
        )

        # 将类别权重移到模型设备
        self.class_weights = self.class_weights.to(self._get_device())

    def _get_device(self):
        """获取模型当前设备（自动适配CPU/GPU）"""
        try:
            return next(self.parameters()).device
        except StopIteration:
            return torch.device('cpu')

    def forward(self, x):
        """前向传播（新增类别权重校准）"""
        x = self.features(x)
        x = torch.flatten(x, 1)  # 展平特征
        x = self.classifier(x)

        # 推理阶段应用类别权重校准（解决metal偏向）
        if not self.training:
            x = x * self.class_weights

        return x

    def set_class_weights(self, weights):
        """设置自定义类别权重"""
        self.class_weights = torch.tensor(weights, dtype=torch.float32).to(self._get_device())


# -----------------------------------------------------------------------------
# 原始AlexNet（保留原结构）
# -----------------------------------------------------------------------------
class AlexNet(nn.Module):
    """原始AlexNet适配版，输入通道改为1（适配音频MFCC单通道）"""

    def __init__(self, num_classes=10):
        super(AlexNet, self).__init__()
        self.features = nn.Sequential(
            # 卷积 输入通道1（音频MFCC），输出通道64 卷积核大小11*11 步长4 零填充2
            nn.Conv2d(1, 64, kernel_size=11, stride=4, padding=2),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2),
            nn.Conv2d(64, 192, kernel_size=5, padding=2),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2),
            nn.Conv2d(192, 384, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(384, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2),
        )
        self.flatten = nn.Flatten()
        # 适配音频特征的全连接层维度（修改自原始256*6*6=9216）
        self.classifier = nn.Sequential(
            nn.Linear(12288, 1024),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.5, inplace=False),
            nn.Linear(1024, 1024),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.3, inplace=False),
            nn.Linear(1024, num_classes),
        )

    def forward(self, x):
        x = self.features(x)
        x = self.flatten(x)
        x = self.classifier(x)
        return x


# -----------------------------------------------------------------------------
# 便捷函数：创建模型实例（新增权重配置）
# -----------------------------------------------------------------------------
def create_audio_alexnet(version='lightweight', num_classes=10, mfcc_dim=40, device=None, class_weights=None):
    """
    创建音频分类用的AlexNet模型实例
    :param version: 模型版本 ('lightweight' 或 'original')
    :param num_classes: 分类类别数
    :param mfcc_dim: MFCC特征维度
    :param device: 运行设备 (torch.device)
    :param class_weights: 类别权重列表，用于校准输出偏向
    :return: 模型实例
    """
    if version == 'lightweight':
        model = LightweightAlexNet(num_classes=num_classes, mfcc_dim=mfcc_dim, class_weights=class_weights)
    elif version == 'original':
        model = AlexNet(num_classes=num_classes)
    else:
        raise ValueError(f"不支持的模型版本: {version}，可选: 'lightweight'/'original'")

    # 移动到指定设备
    if device is not None:
        model = model.to(device)

    return model


# 测试代码（验证模型结构）
if __name__ == '__main__':
    # 测试轻量化版本
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = create_audio_alexnet('lightweight', num_classes=10, mfcc_dim=40, device=device)

    # 生成测试输入 (batch_size=8, channel=1, mfcc_dim=40, time_frames=216)
    test_input = torch.randn(8, 1, 40, 216).to(device)
    output = model(test_input)

    print(f"模型设备: {device}")
    print(f"输入形状: {test_input.shape}")
    print(f"输出形状: {output.shape}")  # 应输出 (8, 10)
    print(f"模型参数量: {sum(p.numel() for p in model.parameters()):,}")

    # 测试原始版本
    original_model = create_audio_alexnet('original', num_classes=10, device=device)
    original_output = original_model(test_input)
    print(f"\n原始模型输出形状: {original_output.shape}")