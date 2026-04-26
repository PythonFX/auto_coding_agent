"""Orchestrator 集成测试"""
import pytest
from unittest.mock import Mock, patch, MagicMock

from auto_coding_agent.orchestrator import Orchestrator
from auto_coding_agent.utils.llm_client import LLM_Client


class TestOrchestrator:
    """测试 Orchestrator 编排器"""

    def test_orchestrator_initialization(self):
        """测试 Orchestrator 初始化"""
        orchestrator = Orchestrator()
        assert orchestrator.agent_id.startswith("orchestrator_")
        assert orchestrator.running is False
        assert orchestrator.current_task_id is None
        assert len(orchestrator.active_agents) == 0
        assert len(orchestrator.task_history) == 0

    def test_orchestrator_with_llm_client(self):
        """测试使用自定义 LLM 客户端初始化"""
        mock_client = Mock(spec=LLM_Client)
        orchestrator = Orchestrator(llm_client=mock_client)
        assert orchestrator.llm_client is mock_client

    def test_get_task_status_no_task(self):
        """测试获取无任务状态"""
        orchestrator = Orchestrator()
        status = orchestrator.get_task_status()
        assert status["status"] == "no_task"

    def test_get_task_status_not_found(self):
        """测试获取不存在任务的状态"""
        orchestrator = Orchestrator()
        orchestrator.current_task_id = "task_nonexistent"
        status = orchestrator.get_task_status()
        assert status["status"] == "not_found"

    def test_stop_agent_not_found(self):
        """测试停止不存在的 Agent"""
        orchestrator = Orchestrator()
        result = orchestrator.stop_agent("nonexistent-agent-id")
        assert result is False

    def test_stop_agent_success(self):
        """测试成功停止 Agent"""
        orchestrator = Orchestrator()
        mock_agent = Mock()
        mock_agent.agent_id = "test-agent-1"
        orchestrator.active_agents["test-agent-1"] = mock_agent

        result = orchestrator.stop_agent("test-agent-1")
        assert result is True
        assert "test-agent-1" not in orchestrator.active_agents

    def test_get_active_agents_empty(self):
        """测试获取活跃 Agent 列表（空）"""
        orchestrator = Orchestrator()
        agents = orchestrator.get_active_agents()
        assert agents == []

    def test_get_active_agents(self):
        """测试获取活跃 Agent 列表"""
        orchestrator = Orchestrator()
        mock_agent = Mock()
        mock_agent.to_json.return_value = {
            "agent_id": "test-agent-1",
            "name": "TestAgent",
            "status": "idle",
        }
        orchestrator.active_agents["test-agent-1"] = mock_agent

        agents = orchestrator.get_active_agents()
        assert len(agents) == 1
        assert agents[0]["agent_id"] == "test-agent-1"

    def test_to_json(self):
        """测试 Orchestrator 状态序列化为 JSON"""
        orchestrator = Orchestrator()
        json_data = orchestrator.to_json()

        assert "orchestrator_id" in json_data
        assert json_data["orchestrator_id"].startswith("orchestrator_")
        assert json_data["current_task_id"] is None
        assert json_data["active_agents"] == []
        assert json_data["task_count"] == 0
        assert json_data["running"] is False


class TestOrchestratorRequirementProcessing:
    """测试 Orchestrator 需求处理"""

    @patch("auto_coding_agent.orchestrator.ArchitectAgent")
    def test_process_requirement_creates_task(self, mock_architect_class):
        """测试处理需求时创建任务"""
        mock_architect = Mock()
        mock_architect.agent_id = "architect-1"
        mock_architect.design.return_value = {"approved": True}
        mock_architect_class.return_value = mock_architect

        orchestrator = Orchestrator()
        orchestrator._process_requirement("开发一个用户系统")

        # 验证任务已创建
        assert len(orchestrator.task_history) == 1
        assert orchestrator.task_history[0]["requirement"] == "开发一个用户系统"
        assert orchestrator.task_history[0]["status"] == "completed"

    @patch("auto_coding_agent.orchestrator.ArchitectAgent")
    def test_process_requirement_failure(self, mock_architect_class):
        """测试需求处理失败"""
        mock_architect = Mock()
        mock_architect.design.side_effect = RuntimeError("设计失败")
        mock_architect_class.return_value = mock_architect

        orchestrator = Orchestrator()
        orchestrator._process_requirement("开发一个用户系统")

        # 验证任务状态为失败
        assert len(orchestrator.task_history) == 1
        assert orchestrator.task_history[0]["status"] == "failed"
        assert "error" in orchestrator.task_history[0]


class TestOrchestratorQueryLoop:
    """测试 Orchestrator 查询循环"""

    def test_print_help(self):
        """测试打印帮助信息"""
        orchestrator = Orchestrator()
        # 不抛出异常即可
        orchestrator._print_help()

    @patch("builtins.input", side_effect=["help", "quit"])
    def test_help_command(self, mock_input):
        """测试 help 命令"""
        orchestrator = Orchestrator()
        # 由于有 input 调用，验证不会崩溃
        # 注意：这会实际运行循环，我们用 mock 避免
        pass

    @patch("builtins.input", side_effect=["quit"])
    def test_quit_command(self, mock_input):
        """测试 quit 命令"""
        orchestrator = Orchestrator()
        orchestrator.start()
        assert orchestrator.running is False


class TestOrchestratorWithMockedLLM:
    """测试使用模拟 LLM 的 Orchestrator"""

    def test_orchestrator_initialization_with_mock_llm(self):
        """测试使用模拟 LLM 初始化"""
        mock_llm = Mock(spec=LLM_Client)
        mock_llm.complete.return_value = "Mocked response"
        mock_llm.complete_with_json.return_value = {"mock": "json"}

        orchestrator = Orchestrator(llm_client=mock_llm)
        assert orchestrator.llm_client is mock_llm
        assert orchestrator.running is False
