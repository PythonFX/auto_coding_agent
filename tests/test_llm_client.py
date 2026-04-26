"""LLM 客户端测试"""
import pytest
from unittest.mock import Mock, patch, MagicMock

from auto_coding_agent.utils.llm_client import LLM_Client


class MockTextBlock:
    """模拟 TextBlock"""
    def __init__(self, text):
        self.type = "text"
        self.text = text


class MockResponse:
    """模拟 LLM 响应"""
    def __init__(self, text, model="test-model"):
        self.content = [MockTextBlock(text)]
        self.model = model
        self.usage = Mock(input_tokens=100, output_tokens=50)


class TestLLMClient:
    """测试 LLM_Client 类"""

    def test_llm_client_initialization(self):
        """测试 LLM_Client 初始化"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
            "ANTHROPIC_BASE_URL": "https://test.api.com",
            "ANTHROPIC_MODEL": "test-model"
        }):
            client = LLM_Client()

            assert client.api_key == "test-key"
            assert client.base_url == "https://test.api.com"
            assert client.model == "test-model"
            assert client.max_tokens == 4096

    def test_llm_client_custom_params(self):
        """测试自定义参数初始化"""
        with patch.dict("os.environ", {}, clear=True):
            client = LLM_Client(
                api_key="custom-key",
                base_url="https://custom.api.com",
                model="custom-model",
                max_tokens=1024,
            )

            assert client.api_key == "custom-key"
            assert client.base_url == "https://custom.api.com"
            assert client.model == "custom-model"
            assert client.max_tokens == 1024

    def test_llm_client_missing_api_key(self):
        """测试缺少 API key 时抛出异常"""
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(ValueError, match="API key is required"):
                LLM_Client(api_key=None)

    def test_extract_text(self):
        """测试从响应中提取文本"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            response = MockResponse("Hello, World!")
            text = client._extract_text(response)

            assert text == "Hello, World!"

    def test_extract_text_no_text_block(self):
        """测试响应中没有 text block 时抛出异常"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            response = Mock()
            response.content = []

            with pytest.raises(ValueError, match="响应中没有 text 类型的 block"):
                client._extract_text(response)

    def test_complete_single_turn(self):
        """测试单轮对话"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse("Test response")

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete(prompt="Hello")

                mock_create.assert_called_once()
                call_kwargs = mock_create.call_args
                assert call_kwargs.kwargs["model"] == "mini-max-m2.7-highspeed"
                assert len(call_kwargs.kwargs["messages"]) == 1
                assert call_kwargs.kwargs["messages"][0]["role"] == "user"
                assert call_kwargs.kwargs["messages"][0]["content"] == "Hello"

                assert result == "Test response"

    def test_complete_with_system_prompt(self):
        """测试带 system prompt 的对话"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse("Test response")

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete(
                    prompt="Hello",
                    system="You are a helpful assistant.",
                )

                call_kwargs = mock_create.call_args
                assert call_kwargs.kwargs["system"] == "You are a helpful assistant."

                assert result == "Test response"

    def test_complete_with_custom_max_tokens(self):
        """测试自定义 max_tokens"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client(max_tokens=100)

            mock_response = MockResponse("Test response")

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete(prompt="Hello", max_tokens=256)

                call_kwargs = mock_create.call_args
                assert call_kwargs.kwargs["max_tokens"] == 256

                assert result == "Test response"

    def test_complete_with_temperature(self):
        """测试自定义 temperature"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse("Test response")

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete(prompt="Hello", temperature=0.5)

                call_kwargs = mock_create.call_args
                assert call_kwargs.kwargs["temperature"] == 0.5

                assert result == "Test response"

    def test_complete_multi_turn(self):
        """测试多轮对话"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            # 已有消息历史
            client.messages = [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"},
            ]

            mock_response = MockResponse("How can I help?")

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete(prompt="What is 1+1?", messages=client.messages)

                call_kwargs = mock_create.call_args
                messages = call_kwargs.kwargs["messages"]

                # 应该包含历史消息加上新的用户消息
                assert len(messages) == 3
                assert messages[0]["role"] == "user"
                assert messages[0]["content"] == "Hello"
                assert messages[1]["role"] == "assistant"
                assert messages[1]["content"] == "Hi there!"
                assert messages[2]["role"] == "user"
                assert messages[2]["content"] == "What is 1+1?"

                assert result == "How can I help?"

    def test_complete_with_json_mode(self):
        """测试 JSON 模式补全"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse('{"name": "test", "value": 123}')

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete_with_json(
                    prompt='{"name": "test"}',
                    system="Return JSON",
                )

                call_kwargs = mock_create.call_args
                # system prompt 应该包含 JSON 格式要求
                assert "JSON" in call_kwargs.kwargs["system"]

                assert result == {"name": "test", "value": 123}

    def test_complete_with_json_removes_markdown(self):
        """测试 JSON 模式移除 markdown 代码块"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse('```json\n{"key": "value"}\n```')

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete_with_json(prompt="Get JSON")

                assert result == {"key": "value"}

    def test_complete_with_json_plain_braces(self):
        """测试 JSON 模式处理纯 JSON（无 markdown）"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse('{"status": "ok"}')

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                result = client.complete_with_json(prompt="Get JSON")

                assert result == {"status": "ok"}

    def test_complete_with_json_invalid_json(self):
        """测试 JSON 模式处理无效 JSON"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            mock_response = MockResponse("This is not JSON")

            with patch.object(client.client.messages, "create", return_value=mock_response) as mock_create:
                with pytest.raises(ValueError, match="无法解析 JSON 响应"):
                    client.complete_with_json(prompt="Get JSON")

    def test_get_usage(self):
        """测试获取 token 使用量"""
        with patch.dict("os.environ", {
            "ANTHROPIC_AUTH_TOKEN": "test-key",
        }):
            client = LLM_Client()

            response = Mock()
            response.usage = Mock(input_tokens=100, output_tokens=50)

            usage = client.get_usage(response)

            assert usage == {"input_tokens": 100, "output_tokens": 50}


class TestLLMClientGlobalInstance:
    """测试全局默认客户端实例"""

    def test_get_default_client_creates_instance(self):
        """测试获取默认客户端时会创建实例"""
        # 保存原始实例
        import auto_coding_agent.utils.llm_client as llm_module
        original_client = llm_module._default_client

        try:
            # 确保没有默认客户端
            llm_module._default_client = None

            with patch.dict("os.environ", {
                "ANTHROPIC_AUTH_TOKEN": "test-key",
                "ANTHROPIC_BASE_URL": "https://test.api.com",
                "ANTHROPIC_MODEL": "mini-max-m2.7-highspeed",
            }):
                client = llm_module.get_default_client()

                assert client is not None
                assert isinstance(client, LLM_Client)
                assert llm_module._default_client is client

        finally:
            # 恢复原始实例
            llm_module._default_client = original_client

    def test_set_default_client(self):
        """测试设置默认客户端"""
        import auto_coding_agent.utils.llm_client as llm_module
        original_client = llm_module._default_client

        try:
            with patch.dict("os.environ", {
                "ANTHROPIC_AUTH_TOKEN": "test-key",
            }):
                new_client = LLM_Client()
                llm_module.set_default_client(new_client)

                assert llm_module._default_client is new_client

        finally:
            # 恢复原始实例
            llm_module._default_client = original_client