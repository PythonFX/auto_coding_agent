"""测试 MiniMax 兼容 Anthropic Messages API 的同步调用"""

import os
import pytest
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


def _extract_text(response):
    """从 response.content 中提取 TextBlock 的文本，跳过 ThinkingBlock"""
    for block in response.content:
        if block.type == "text":
            return block.text
    raise ValueError("响应中没有 text 类型的 block")


@pytest.fixture
def client():
    return Anthropic(
        api_key=os.environ["ANTHROPIC_AUTH_TOKEN"],
        base_url=os.environ["ANTHROPIC_BASE_URL"],
    )


def test_sync_message_call(client):
    """测试同步调用 MiniMax 兼容 Anthropic Messages API"""
    response = client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", "mini-max-m2.7-highspeed"),
        max_tokens=256,
        messages=[
            {"role": "user", "content": "请用一句话回答：1+1等于几？"},
        ],
    )

    assert response is not None
    assert hasattr(response, "content")
    assert len(response.content) > 0
    assert hasattr(response, "model")
    assert hasattr(response, "usage")
    assert response.usage.input_tokens > 0
    assert response.usage.output_tokens > 0

    text = _extract_text(response)
    assert len(text) > 0
    print(f"\n模型: {response.model}")
    print(f"回复: {text}")
    print(f"Token 用量: input={response.usage.input_tokens}, output={response.usage.output_tokens}")


def test_sync_multi_turn(client):
    """测试多轮对话"""
    response = client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", "mini-max-m2.7-highspeed"),
        max_tokens=256,
        messages=[
            {"role": "user", "content": "我的名字是小明"},
            {"role": "assistant", "content": "你好小明！有什么可以帮你的吗？"},
            {"role": "user", "content": "我叫什么名字？"},
        ],
    )

    text = _extract_text(response)
    assert "小明" in text
    print(f"\n多轮对话回复: {text}")


def test_sync_system_prompt(client):
    """测试 system prompt"""
    response = client.messages.create(
        model=os.environ.get("ANTHROPIC_MODEL", "mini-max-m2.7-highspeed"),
        max_tokens=256,
        system="你是一个只回答数字的助手，不要输出任何文字，只输出数字。",
        messages=[
            {"role": "user", "content": "3乘以7等于多少？"},
        ],
    )

    text = _extract_text(response)
    assert "21" in text
    print(f"\nSystem prompt 回复: {text}")
