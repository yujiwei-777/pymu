# adapters/doubao_adapter.py
import requests
import json
from app.ai_self_play.config.ai_config import provider_headers
from abc import ABC
from typing import Dict, List, Optional
from app.ai_self_play.adapters.base_adapter import BaseAIAdapter


class DoubaoAdapter(BaseAIAdapter):
    """AI适配器：适配Open WebUI的Qwen2:0.5b模型（替换原本地Ollama逻辑）"""

    def __init__(self, config: Dict):
        """
        初始化Doubao适配器
        :param config: 配置字典，包含以下关键字段：
            - api_key: Open WebUI API密钥
            - jwt_token: Open WebUI JWT令牌
            - base_url: API请求基础地址
            - model: 模型名称（qwen2:0.5b）
            - timeout: 请求超时时间（默认30）
            - max_retries: 最大重试次数（默认3）
        """
        super().__init__(config)
        self.jwt_token = config.get("jwt_token")    # Open WebUI JWT令牌
        self.base_url = config.get("base_url")
        self.model = config.get("model")            # qwen2:0.5b

    def generate(self, messages: List[Dict], **kwargs) -> Optional[str]:
        """
        核心生成方法：调用Open WebUI API生成文本（适配qwen2:0.5b）
        :param messages: 对话消息列表，格式如 [{"role": "user", "content": "xxx"}, ...]
        :param kwargs: 额外参数（如temperature、top_p等）
        :return: 生成的文本，失败返回None
        """
        # 校验核心配置
        if not self.base_url or not self.model:
            print("Doubao(Open WebUI)配置缺失：base_url/model")
            return None

        # 构造请求头
        headers = provider_headers({'jwt_token': self.jwt_token, 'api_key': self.api_key})

        # 构造请求参数
        data = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2000)
        }

        # 重试机制
        for _ in range(self.max_retries):
            try:
                response = requests.post(
                    self.base_url,
                    headers=headers,
                    json=data,
                    timeout=self.timeout
                )
                response.raise_for_status()
                result = response.json()

                # 解析响应内容
                if "choices" in result and len(result["choices"]) > 0:
                    choice = result["choices"][0]
                    if "message" in choice and "content" in choice["message"]:
                        content = choice["message"]["content"].strip()
                        if content:
                            return content
                        else:
                            print(f"Doubao(Open WebUI)返回空内容: {result}")
                    else:
                        print(f"Doubao(Open WebUI)返回无message.content: {result}")
                else:
                    print(f"Doubao(Open WebUI)返回无choices字段: {result}")

            except requests.exceptions.HTTPError as e:
                error_detail = response.text if hasattr(response, 'text') else str(e)
                print(f"Doubao(Open WebUI) HTTP错误: {response.status_code} - {error_detail}")
            except json.JSONDecodeError as e:
                print(f"Doubao(Open WebUI)响应非JSON: {e} (内容：{response.text[:200] if hasattr(response, 'text') else '空'})")
            except Exception as e:
                print(f"Doubao(Open WebUI)生成失败: {e}")
            continue
        return None

    def health_check(self) -> bool:
        """
        健康检查：判断Qwen2:0.5b服务是否可用
        :return: 可用返回True，否则False
        """
        test_messages = [{"role": "user", "content": "健康检查：返回ok即可"}]
        try:
            result = self.generate(test_messages)
            return result is not None and "ok" in result.lower()
        except Exception as e:
            print(f"Doubao(Open WebUI)健康检查失败: {e}")
            return False
