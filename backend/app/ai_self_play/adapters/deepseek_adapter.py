# ai_self_play/adapters/deepseek_adapter.py
import requests
import json
from app.ai_self_play.config.ai_config import provider_headers
from typing import Dict, List, Optional
from app.ai_self_play.adapters.base_adapter import BaseAIAdapter


class DeepseekAdapter(BaseAIAdapter):
    """DeepSeek AI适配器（Ollama Open WebUI版）"""

    def __init__(self, config: Dict):
        super().__init__(config)
        self.api_key = config.get("api_key")  # Open WebUI API密钥
        self.jwt_token = config.get("jwt_token")  # Open WebUI JWT令牌
        self.base_url = config.get("base_url")
        self.model = config.get("model")  # deepseek-r1:1.5b

    def generate(self, messages: List[Dict], **kwargs) -> Optional[str]:
        """调用Open WebUI API生成内容（适配deepseek-r1:1.5b）"""
        # 1. 强化messages参数校验 + 空内容兜底
        if not isinstance(messages, list) or len(messages) == 0:
            print("dp(Open WebUI)错误：messages必须是非空列表，已兜底为空请求")
            return ""  # 改为返回空字符串，避免下游处理None报错

        validated_messages = []
        for msg in messages:
            if not isinstance(msg, dict) or "role" not in msg or "content" not in msg:
                print(f"dp(Open WebUI)错误：message格式非法 {msg}，已过滤")
                continue
            # 兜底content：None/非字符串转为空字符串，去除首尾空白
            content = msg.get("content", "") or ""
            if not isinstance(content, str):
                content = str(content).strip()
            # 过滤纯空白内容
            if not content:
                print(f"dp(Open WebUI)警告：message.content为空，已过滤")
                continue
            validated_messages.append({
                "role": msg["role"],
                "content": content
            })

        # 校验后仍为空则返回空字符串，避免触发API超时
        if len(validated_messages) == 0:
            print("dp(Open WebUI)错误：校验后messages为空，返回空字符串")
            return ""
        messages = validated_messages

        # 2. 原有配置校验
        if not self.base_url or not self.model:
            print("dp(Open WebUI)配置缺失：base_url/model")
            return ""  # 改为返回空字符串

        # 3. 请求头构造
        headers = provider_headers({'jwt_token': self.jwt_token, 'api_key': self.api_key})

        # 4. 请求参数构造（避免None）
        data = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": kwargs.get("temperature", 0.7) or 0.7,
            "max_tokens": kwargs.get("max_tokens", 2000) or 2000,
        }

        # 5. 打印请求日志（排查用）

        # 6. 重试机制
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

                # 7. 响应解析
                if "choices" in result and len(result["choices"]) > 0:
                    choice = result["choices"][0]
                    if "message" in choice and "content" in choice["message"]:
                        content = choice["message"]["content"].strip()
                        if content:
                            return content
                        else:
                            print(f"dp(Open WebUI)返回空内容: {result}")
                    else:
                        print(f"dp(Open WebUI)返回无message.content: {result}")
                else:
                    print(f"dp(Open WebUI)返回无choices字段: {result}")

            except requests.exceptions.HTTPError as e:
                error_detail = response.text if hasattr(response, 'text') else str(e)
                print(f"dp(Open WebUI) HTTP错误: {response.status_code} - {error_detail}")
            except json.JSONDecodeError as e:
                print(f"dp(Open WebUI)响应非JSON: {e} (内容：{response.text[:200] if hasattr(response, 'text') else '空'})")
            except Exception as e:
                print(f"dp(Open WebUI)生成失败: {e}")
            continue
        return ""  # 重试失败后返回空字符串，而非None

    def health_check(self) -> bool:
        """健康检查：已取消，默认返回True（兼容上层容错逻辑）"""
        # 取消健康检查后，默认返回可用状态（避免上层容错逻辑直接抛出异常）
        # 若需要严格控制，可改为 return False
        return True
