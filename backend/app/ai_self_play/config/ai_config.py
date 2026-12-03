import logging
import os
import time

import requests

logger = logging.getLogger(__name__)


def provider_config(name, model):
    prefix = name.upper()
    return {
        'base_url': os.getenv(f'{prefix}_BASE_URL') or os.getenv('AI_BASE_URL', ''),
        'jwt_token': os.getenv(f'{prefix}_JWT_TOKEN') or os.getenv('AI_JWT_TOKEN', ''),
        'api_key': os.getenv(f'{prefix}_API_KEY') or os.getenv('AI_API_KEY', ''),
        'model': os.getenv(f'{prefix}_MODEL', model),
        'timeout': 30,
        'max_retries': 3,
    }


AI_CONFIGS = {
    'deepseek': provider_config('deepseek', 'deepseek-r1:1.5b'),
    'kimi': provider_config('kimi', 'gemma:2b'),
    'doubao': provider_config('doubao', 'qwen2:0.5b'),
}


def provider_headers(config):
    headers = {'Content-Type': 'application/json'}
    if config['jwt_token']:
        headers['Authorization'] = f"Bearer {config['jwt_token']}"
    if config['api_key']:
        headers['X-API-Key'] = config['api_key']
    return headers


# 博弈系统配置（无需修改）
GAME_CONFIG = {
    "max_iterations": 5,
    "min_evaluation_score": 60,
    "fallback_ai": "deepseek",
    "evaluation_weight": {
        "critic": 0.6,
        "creative": 0.4
    }
}

def call_ai(ai_name, messages):
    config = AI_CONFIGS.get(ai_name)
    if not config or not config['base_url']:
        return None
    return call_open_webui_api(config, messages)


def call_open_webui_api(config, messages):
    payload = {
        'model': config['model'],
        'messages': messages,
        'stream': False,
        'temperature': 0.7,
        'max_tokens': 2000,
    }
    for attempt in range(config['max_retries']):
        try:
            response = requests.post(
                config['base_url'], headers=provider_headers(config),
                json=payload, timeout=config['timeout'],
            )
            response.raise_for_status()
            return extract_content_from_response('open_webui', response.json())
        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else None
            logger.warning('AI provider request failed (%s, status=%s)', type(exc).__name__, status)
            if status and 400 <= status < 500 and status != 429:
                break
            if attempt + 1 < config['max_retries']:
                time.sleep(attempt + 1)
    return None


def extract_content_from_response(ai_name, result):
    if not isinstance(result, dict):
        return None
    choices = result.get('choices')
    message = choices[0].get('message') if choices and isinstance(choices[0], dict) else result.get('message')
    content = message.get('content') if isinstance(message, dict) else None
    return content.strip() if isinstance(content, str) else None
