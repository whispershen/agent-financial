"""
智谱 API 客户端
使用 glm-4-flash 模型进行对话生成
"""

import requests
import os
from dotenv import load_dotenv

load_dotenv()

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
DEFAULT_MODEL = "glm-4-flash"


def call_zhipu(
    prompt: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.7,
    max_tokens: int = 2000,
    system_prompt: str = None
) -> str:
    """
    调用智谱对话 API
    
    Args:
        prompt: 用户输入的提示
        model: 模型名称，默认 glm-4-flash
        temperature: 温度参数，控制随机性
        max_tokens: 最大生成的 token 数
        system_prompt: 系统提示词
    
    Returns:
        str: 模型生成的回复
    """
    if not ZHIPU_API_KEY:
        raise ValueError("未设置 ZHIPU_API_KEY 环境变量")
    
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    
    data = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    try:
        response = requests.post(ZHIPU_API_URL, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except requests.exceptions.Timeout:
        raise TimeoutError("智谱 API 请求超时")
    except requests.exceptions.RequestException as e:
        raise ConnectionError(f"智谱 API 请求失败: {str(e)}")
    except (KeyError, IndexError) as e:
        raise ValueError(f"智谱 API 响应格式错误: {str(e)}, 响应: {response.text}")


def call_zhipu_messages(
    messages: list,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.7,
    max_tokens: int = 2000
) -> str:
    """
    使用消息列表调用智谱对话 API
    
    Args:
        messages: 消息列表，格式如 [{"role": "user", "content": "..."}]
        model: 模型名称
        temperature: 温度参数
        max_tokens: 最大 token 数
    
    Returns:
        str: 模型生成的回复
    """
    if not ZHIPU_API_KEY:
        raise ValueError("未设置 ZHIPU_API_KEY 环境变量")
    
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    try:
        response = requests.post(ZHIPU_API_URL, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except requests.exceptions.Timeout:
        raise TimeoutError("智谱 API 请求超时")
    except requests.exceptions.RequestException as e:
        raise ConnectionError(f"智谱 API 请求失败: {str(e)}")
    except (KeyError, IndexError) as e:
        raise ValueError(f"智谱 API 响应格式错误: {str(e)}, 响应: {response.text}")


if __name__ == "__main__":
    print("测试智谱 API...")
    
    try:
        # 简单测试
        result = call_zhipu("你好，请用一句话介绍自己")
        print(f"回复: {result}")
    except Exception as e:
        print(f"错误: {e}")
