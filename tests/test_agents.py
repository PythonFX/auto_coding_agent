"""Agent 基类测试"""
import pytest

from auto_coding_agent.agents.base import Agent, Message


class DummyAgent(Agent):
    """测试用 Agent"""

    def _get_default_system_prompt(self) -> str:
        return "You are a test agent."


class TestAgent:
    """测试 Agent 基类"""

    def test_agent_initialization(self):
        """测试 Agent 初始化"""
        agent = DummyAgent(name="TestAgent")
        assert agent.name == "TestAgent"
        assert agent.status == "idle"
        assert agent.agent_id.startswith("DummyAgent_")

    def test_agent_with_custom_id(self):
        """测试使用自定义 ID"""
        agent = DummyAgent(agent_id="custom-id", name="TestAgent")
        assert agent.agent_id == "custom-id"

    def test_add_message(self):
        """测试添加消息"""
        agent = DummyAgent()
        agent.add_message("user", "Hello")
        assert len(agent.messages) == 1
        assert agent.messages[0]["role"] == "user"
        assert agent.messages[0]["content"] == "Hello"

    def test_clear_messages(self):
        """测试清空消息"""
        agent = DummyAgent()
        agent.add_message("user", "Hello")
        agent.add_message("assistant", "Hi")
        agent.clear_messages()
        assert len(agent.messages) == 0

    def test_max_history(self):
        """测试消息历史限制"""
        agent = DummyAgent(max_history=3)
        for i in range(5):
            agent.add_message("user", f"Message {i}")
        assert len(agent.messages) == 3
        # 应该是最后3条
        assert agent.messages[-1]["content"] == "Message 4"

    def test_to_json(self):
        """测试 JSON 序列化"""
        agent = DummyAgent(name="TestAgent")
        json_data = agent.to_json()
        assert json_data["name"] == "TestAgent"
        assert json_data["status"] == "idle"
        assert "agent_id" in json_data


class TestMessage:
    """测试 Message 类"""

    def test_create_message(self):
        """测试创建消息"""
        msg = Message(
            sender="agent-1",
            receiver="agent-2",
            content="Hello",
            message_type="text",
        )
        assert msg.sender == "agent-1"
        assert msg.receiver == "agent-2"
        assert msg.content == "Hello"
        assert msg.message_type == "text"

    def test_message_to_json(self):
        """测试消息 JSON 序列化"""
        msg = Message(
            sender="agent-1",
            receiver="agent-2",
            content={"key": "value"},
            message_type="json",
        )
        json_data = msg.to_json()
        assert json_data["sender"] == "agent-1"
        assert json_data["content"] == {"key": "value"}
        assert "timestamp" in json_data

    def test_message_from_json(self):
        """测试消息 JSON 反序列化"""
        json_data = {
            "id": "msg-123",
            "sender": "agent-1",
            "receiver": "agent-2",
            "content": "Hello",
            "type": "text",
            "timestamp": "2024-01-01T00:00:00",
        }
        msg = Message.from_json(json_data)
        assert msg.id == "msg-123"
        assert msg.sender == "agent-1"
        assert msg.content == "Hello"
