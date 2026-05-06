"""
LangGraph 旅行规划工作流 - 大模型配置
支持 DashScope、OpenAI、Azure OpenAI、DeepSeek 等模型
"""
import sys
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import os
from typing import Optional

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, AzureChatOpenAI

# 加载环境变量
load_dotenv()

# 启用 LangSmith 追踪（如果配置了）
if os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true" and os.getenv("LANGCHAIN_API_KEY"):
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_ENDPOINT"] = os.getenv(
        "LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
    os.environ["LANGCHAIN_API_KEY"] = os.getenv("LANGCHAIN_API_KEY")
    os.environ["LANGCHAIN_PROJECT"] = os.getenv(
        "LANGCHAIN_PROJECT", "travel-planning")
    print("📊 LangSmith 追踪已启用")


def get_llm() -> Optional[ChatOpenAI]:
    """
    获取大模型实例
    优先级：DashScope > Azure OpenAI > OpenAI > DeepSeek
    """
    # 检查 DashScope 配置（阿里云灵积，兼容 OpenAI 接口）
    dashscope_api_key = os.getenv("DASHSCOPE_API_KEY")
    dashscope_api_url = os.getenv("DASHSCOPE_API_URL")

    if dashscope_api_key:
        print("🚀 使用 DashScope（阿里云灵积）模型")
        return ChatOpenAI(
            model=os.getenv("DASHSCOPE_MODEL_NAME", "qwen3.5-plus"),
            temperature=0.7,
            base_url=dashscope_api_url if dashscope_api_url else "https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=dashscope_api_key,
        )
    # 检查 Azure OpenAI 配置
    azure_api_key = os.getenv("AZURE_OPENAI_API_KEY")
    azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")

    if azure_api_key and azure_endpoint and azure_deployment:
        print("🔮 使用 Azure OpenAI 模型")
        return AzureChatOpenAI(
            azure_deployment=azure_deployment,
            api_version=os.getenv(
                "AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
            temperature=0.7,
        )

    # 检查 OpenAI 配置
    openai_api_key = os.getenv("OPENAI_API_KEY")

    if openai_api_key:
        print("🤖 使用 OpenAI 模型")
        api_base = os.getenv("OPENAI_API_BASE")
        model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini")

        return ChatOpenAI(
            model=model_name,
            temperature=0.7,
            base_url=api_base if api_base else None,
        )

    # 检查 DeepSeek 或其他兼容 API
    deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
    if deepseek_api_key:
        print("🧠 使用 DeepSeek 模型")
        return ChatOpenAI(
            model=os.getenv("DEEPSEEK_MODEL_NAME", "deepseek-chat"),
            temperature=0.7,
            base_url=os.getenv("DEEPSEEK_API_BASE",
                               "https://api.deepseek.com/v1"),
            api_key=deepseek_api_key,
        )

    print("⚠️ 未配置大模型 API，将使用模拟数据")
    return None


# 全局 LLM 实例（懒加载）
_llm_instance: Optional[ChatOpenAI] = None


def get_llm_instance() -> Optional[ChatOpenAI]:
    """获取 LLM 实例（单例模式）"""
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = get_llm()
    return _llm_instance


def reset_llm_instance():
    """重置 LLM 实例"""
    global _llm_instance
    _llm_instance = None


# ==================== LLM 辅助函数 ====================

async def call_llm_async(prompt: str, system_prompt: Optional[str] = None) -> str:
    """异步调用 LLM"""
    llm = get_llm_instance()

    if llm is None:
        return ""

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = await llm.ainvoke(messages)
    return response.content


def call_llm(prompt: str, system_prompt: Optional[str] = None) -> str:
    """同步调用 LLM"""
    llm = get_llm_instance()

    if llm is None:
        return ""

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = llm.invoke(messages)
    return response.content


def parse_llm_json_response(response: str) -> dict:
    """解析 LLM 返回的 JSON 格式响应"""
    import json
    import re

    # 尝试直接解析
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass

    # 尝试提取 JSON 块
    json_match = re.search(r'\{[\s\S]*\}', response)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass

    # 尝试提取列表
    list_match = re.search(r'\[[\s\S]*\]', response)
    if list_match:
        try:
            return {"result": json.loads(list_match.group())}
        except json.JSONDecodeError:
            pass

    return {"raw_response": response}
