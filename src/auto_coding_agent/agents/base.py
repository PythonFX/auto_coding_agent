"""Agent 基类：所有 Agent 的公共父类"""
import json
import uuid
from abc import ABC, abstractmethod
from typing import Optional, Any
from datetime import datetime

from ..utils.llm_client import LLM_Client


class Agent(ABC):
    """Agent 基类

    提供所有 Agent 的公共功能：
    - 唯一标识
    - LLM 客户端
    - 消息历史
    - 上下文管理
    """

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        llm_client: Optional[LLM_Client] = None,
        system_prompt: Optional[str] = None,
        max_history: int = 100,
    ):
        """初始化 Agent

        Args:
            agent_id: Agent 唯一标识，默认自动生成
            name: Agent 名称
            llm_client: LLM 客户端，默认使用全局客户端
            system_prompt: System prompt
            max_history: 最大消息历史记录数
        """
        self.agent_id = agent_id or f"{self.__class__.__name__}_{uuid.uuid4().hex[:8]}"
        self.name = name or self.__class__.__name__
        self.llm_client = llm_client or LLM_Client()
        self.system_prompt = system_prompt or self._get_default_system_prompt()
        self.max_history = max_history
        self.messages: list[dict] = []
        self.created_at = datetime.now().isoformat()
        self.status = "idle"

    @abstractmethod
    def _get_default_system_prompt(self) -> str:
        """获取默认的 system prompt

        Returns:
            默认 system prompt 字符串
        """
        pass

    def add_message(self, role: str, content: str) -> None:
        """添加消息到历史记录

        Args:
            role: 角色 (user/assistant/system)
            content: 消息内容
        """
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })

        # 限制历史记录长度
        if len(self.messages) > self.max_history:
            self.messages = self.messages[-self.max_history:]

    def clear_messages(self) -> None:
        """清空消息历史"""
        self.messages = []

    def _prepare_messages(self, user_prompt: str) -> list:
        """准备发送给 LLM 的消息列表

        Args:
            user_prompt: 用户输入的 prompt

        Returns:
            消息列表
        """
        messages = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.extend(self.messages)
        messages.append({"role": "user", "content": user_prompt})
        return messages

    def complete(self, prompt: str, max_tokens: Optional[int] = None) -> str:
        """使用 LLM 生成响应

        Args:
            prompt: 用户 prompt
            max_tokens: 最大 token 数

        Returns:
            LLM 生成的响应文本
        """
        self.status = "thinking"
        messages = self._prepare_messages(prompt)

        try:
            response = self.llm_client.complete(
                prompt=prompt,
                messages=self.messages,
                max_tokens=max_tokens,
            )

            # 记录消息
            self.add_message("user", prompt)
            self.add_message("assistant", response)
            self.status = "idle"

            return response
        except Exception as e:
            self.status = "error"
            raise RuntimeError(f"{self.name} 调用 LLM 失败: {e}")

    def complete_json(self, prompt: str, max_tokens: Optional[int] = None) -> dict:
        """使用 LLM 生成 JSON 格式的响应

        Args:
            prompt: 用户 prompt
            max_tokens: 最大 token 数

        Returns:
            解析后的 JSON 字典
        """
        self.status = "thinking"
        messages = self._prepare_messages(prompt)

        try:
            response = self.llm_client.complete_with_json(
                prompt=prompt,
                system=self.system_prompt,
                max_tokens=max_tokens,
            )

            # 记录消息
            self.add_message("user", prompt)
            self.add_message("assistant", json.dumps(response))
            self.status = "idle"

            return response
        except Exception as e:
            self.status = "error"
            raise RuntimeError(f"{self.name} 调用 LLM 失败: {e}")

    def to_json(self) -> dict:
        """将 Agent 状态转换为 JSON

        Returns:
            包含 Agent 状态的字典
        """
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "status": self.status,
            "created_at": self.created_at,
            "message_count": len(self.messages),
        }

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.agent_id} name={self.name} status={self.status}>"


class Message:
    """Agent 间通信的消息格式"""

    def __init__(
        self,
        sender: str,
        receiver: str,
        content: Any,
        message_type: str = "text",
        metadata: Optional[dict] = None,
    ):
        """初始化消息

        Args:
            sender: 发送者 ID
            receiver: 接收者 ID
            content: 消息内容
            message_type: 消息类型 (text/json/task/status)
            metadata: 附加元数据
        """
        self.id = uuid.uuid4().hex
        self.sender = sender
        self.receiver = receiver
        self.content = content
        self.message_type = message_type
        self.metadata = metadata or {}
        self.timestamp = datetime.now().isoformat()

    def to_json(self) -> dict:
        """将消息转换为 JSON 格式"""
        return {
            "id": self.id,
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "type": self.message_type,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_json(cls, data: dict) -> "Message":
        """从 JSON 创建消息"""
        msg = cls(
            sender=data["sender"],
            receiver=data["receiver"],
            content=data["content"],
            message_type=data.get("type", "text"),
            metadata=data.get("metadata", {}),
        )
        msg.id = data.get("id", msg.id)
        msg.timestamp = data.get("timestamp", msg.timestamp)
        return msg

    def __repr__(self) -> str:
        return f"<Message from={self.sender} to={self.receiver} type={self.message_type}>"
