"""LLM 调用客户端 - 封装 Anthropic SDK，提供统一接口"""
import os
from typing import Optional, Any
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()


class LLM_Client:
    """LLM 客户端封装类

    支持 MiniMax M2.7 HighSpeed 模型（后续可扩展支持其他模型）
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 4096,
    ):
        """初始化 LLM 客户端

        Args:
            api_key: API 密钥，默认从环境变量 ANTHROPIC_AUTH_TOKEN 读取
            base_url: API 基础URL，默认从环境变量 ANTHROPIC_BASE_URL 读取
            model: 模型名称，默认从环境变量 ANTHROPIC_MODEL 读取
            max_tokens: 最大生成 token 数
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_AUTH_TOKEN")
        self.base_url = base_url or os.environ.get("ANTHROPIC_BASE_URL")
        self.model = model or os.environ.get("ANTHROPIC_MODEL", "mini-max-m2.7-highspeed")
        self.max_tokens = max_tokens

        if not self.api_key:
            raise ValueError("API key is required. Set ANTHROPIC_AUTH_TOKEN environment variable or pass api_key parameter.")

        self.client = Anthropic(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def _extract_text(self, response) -> str:
        """从响应中提取文本内容，跳过 ThinkingBlock"""
        for block in response.content:
            if block.type == "text":
                return block.text
        raise ValueError("响应中没有 text 类型的 block")

    def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 1.0,
        messages: Optional[list] = None,
    ) -> str:
        """生成文本补全

        Args:
            prompt: 用户 prompt
            system: system prompt
            max_tokens: 最大 token 数，默认使用初始化时的值
            temperature: 温度参数
            messages: 多轮对话消息列表

        Returns:
            生成的文本内容
        """
        if messages is not None:
            # 多轮对话模式
            all_messages = messages + [{"role": "user", "content": prompt}]
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.max_tokens,
                system=system,
                messages=all_messages,
                temperature=temperature,
            )
        else:
            # 单轮对话模式
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.max_tokens,
                system=system,
                messages=[
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
            )

        return self._extract_text(response)

    def complete_with_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 1.0,
    ) -> dict:
        """生成 JSON 格式的响应

        Args:
            prompt: 用户 prompt
            system: system prompt
            max_tokens: 最大 token 数
            temperature: 温度参数

        Returns:
            解析后的 JSON 字典
        """
        import json

        # 添加 JSON 格式要求到 system prompt
        json_system = (system or "") + "\n\n请以 JSON 格式输出响应，不要包含 markdown 代码块标记。"
        text = self.complete(
            prompt=prompt,
            system=json_system,
            max_tokens=max_tokens or self.max_tokens,
            temperature=temperature,
        )

        # 尝试解析 JSON
        try:
            # 尝试去掉可能的 markdown 代码块标记
            text = text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]

            return json.loads(text.strip())
        except json.JSONDecodeError as e:
            raise ValueError(f"无法解析 JSON 响应: {e}\n响应内容: {text}")

    def get_usage(self, response) -> dict:
        """获取 token 使用量

        Args:
            response: LLM 响应对象

        Returns:
            包含 input_tokens 和 output_tokens 的字典
        """
        return {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }


# 全局默认客户端实例
_default_client: Optional[LLM_Client] = None


def get_default_client() -> LLM_Client:
    """获取全局默认 LLM 客户端实例"""
    global _default_client
    if _default_client is None:
        _default_client = LLM_Client()
    return _default_client


def set_default_client(client: LLM_Client) -> None:
    """设置全局默认 LLM 客户端实例"""
    global _default_client
    _default_client = client
