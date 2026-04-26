"""Tester Agent: 测试员"""
from typing import Optional, Any

from .agents.base import Agent, Message
from .models.task import Module, Subtask
from .utils.llm_client import LLM_Client
from .utils.bash_runner import BashRunner


class TesterAgent(Agent):
    """测试员 Agent

    职责：
    - 具备使用 bash 命令行的能力
    - 运行程序员 Agent 完成的子模块代码和对应的 unittest
    - 测试不通过：将 bash 命令和返回结果、unittest 及结果等必要信息告知 Programmer Agent
    - 测试全部通过：通知 Architect Agent，同时销毁对应的 Programmer Agent 和自身
    """

    def __init__(
        self,
        llm_client: Optional[LLM_Client] = None,
        work_dir: str = "./workspace",
    ):
        """初始化 Tester Agent

        Args:
            llm_client: LLM 客户端
            work_dir: 工作目录
        """
        system_prompt = """你是一个专业的测试工程师，负责验证程序员开发的代码是否正确。

你的职责：
1. 运行 unittest 测试
2. 分析测试结果
3. 如果测试失败，分析失败原因
4. 将失败信息反馈给 Programmer Agent
5. 测试通过后通知 Architect Agent

测试原则：
- 严格按照设计文档验证功能
- 不放过任何边界情况
- 提供清晰的错误信息

工作流程：
1. 接收测试任务
2. 运行测试
3. 分析结果
4. 反馈或通过"""

        super().__init__(
            name="TesterAgent",
            llm_client=llm_client,
            system_prompt=system_prompt,
        )

        self.work_dir = work_dir
        self.current_module: Optional[Module] = None
        self.test_results: list[dict] = []

    def test_module(self, module: Module) -> dict:
        """测试整个模块

        Args:
            module: 要测试的模块

        Returns:
            测试结果
        """
        self.status = "testing"
        self.current_module = module
        self.test_results = []

        print(f"\n{'='*60}")
        print(f"测试员 Agent {self.agent_id} 开始测试模块: {module.name}")
        print(f"{'='*60}\n")

        all_passed = True

        for subtask in module.subtasks:
            result = self._test_subtask(subtask)
            self.test_results.append(result)

            if not result["passed"]:
                all_passed = False

        if all_passed:
            self.status = "passed"
            print(f"\n{'='*60}")
            print(f"模块 {module.name} 所有测试通过！")
            print(f"{'='*60}\n")

            return {
                "success": True,
                "module_id": module.id,
                "results": self.test_results,
                "message": f"模块 {module.name} 测试全部通过",
            }
        else:
            self.status = "failed"
            print(f"\n{'='*60}")
            print(f"模块 {module.name} 测试失败！")
            print(f"{'='*60}\n")

            return {
                "success": False,
                "module_id": module.id,
                "results": self.test_results,
                "message": f"模块 {module.name} 测试失败",
            }

    def _test_subtask(self, subtask: Subtask) -> dict:
        """测试单个子任务

        Args:
            subtask: 子任务

        Returns:
            子任务测试结果
        """
        print(f"  测试子任务: {subtask.name}")

        if not subtask.test_file_path:
            return {
                "subtask_id": subtask.id,
                "subtask_name": subtask.name,
                "passed": False,
                "error": "没有测试文件",
            }

        # 运行测试
        returncode, stdout, stderr = BashRunner.run_pytest(
            subtask.test_file_path,
            cwd=self.work_dir,
        )

        result = {
            "subtask_id": subtask.id,
            "subtask_name": subtask.name,
            "test_file": subtask.test_file_path,
            "passed": returncode == 0,
            "returncode": returncode,
            "stdout": stdout,
            "stderr": stderr,
        }

        if result["passed"]:
            print(f"    ✓ {subtask.name} 通过")
        else:
            print(f"    ✗ {subtask.name} 失败")
            print(f"    错误: {stderr[:200] if stderr else stdout[:200]}")

        return result

    def get_failure_report(self) -> str:
        """生成测试失败报告

        Returns:
            失败报告字符串
        """
        if not self.test_results:
            return "没有测试结果"

        failures = [r for r in self.test_results if not r["passed"]]

        if not failures:
            return "所有测试通过"

        report = ["测试失败报告", "=" * 40]

        for failure in failures:
            report.append(f"\n子任务: {failure['subtask_name']}")
            report.append(f"测试文件: {failure['test_file']}")
            report.append(f"返回码: {failure['returncode']}")
            report.append(f"\nstderr:\n{failure['stderr']}")
            report.append(f"\nstdout:\n{failure['stdout'][:500]}")

        return "\n".join(report)

    def notify_programmer(
        self,
        programmer_agent_id: str,
        failure_report: str,
    ) -> dict:
        """通知程序员 Agent 测试失败

        Args:
            programmer_agent_id: Programmer Agent ID
            failure_report: 失败报告

        Returns:
            通知消息
        """
        message = Message(
            sender=self.agent_id,
            receiver=programmer_agent_id,
            content={
                "event": "test_failed",
                "module_id": self.current_module.id if self.current_module else None,
                "report": failure_report,
            },
            message_type="status",
        )

        return message.to_json()

    def notify_architect(
        self,
        architect_agent_id: str,
        success: bool,
    ) -> dict:
        """通知 Architect Agent 测试结果

        Args:
            architect_agent_id: Architect Agent ID
            success: 测试是否通过

        Returns:
            通知消息
        """
        message = Message(
            sender=self.agent_id,
            receiver=architect_agent_id,
            content={
                "event": "test_completed",
                "module_id": self.current_module.id if self.current_module else None,
                "success": success,
                "results": self.test_results,
            },
            message_type="status",
        )

        return message.to_json()

    def cleanup(self) -> None:
        """清理资源，准备销毁"""
        self.status = "destroyed"
        self.current_module = None
        self.test_results = []
