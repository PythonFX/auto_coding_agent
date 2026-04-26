"""Orchestrator: query 循环、用户交互、Agent 调度"""
import uuid
from datetime import datetime
from typing import Optional, Any

from .agents.base import Agent, Message
from .utils.llm_client import LLM_Client
from .architect import ArchitectAgent


class Orchestrator:
    """编排器：整个系统的入口和调度中心

    职责：
    - 维护 query 循环，接收用户输入
    - 理解用户需求
    - 调用合适的工具和 Agent 完成任务
    - 管理 Agent 生命周期
    """

    def __init__(self, llm_client: Optional[LLM_Client] = None):
        """初始化 Orchestrator

        Args:
            llm_client: LLM 客户端
        """
        self.agent_id = f"orchestrator_{uuid.uuid4().hex[:8]}"
        self.llm_client = llm_client or LLM_Client()
        self.active_agents: dict[str, Agent] = {}
        self.task_history: list[dict] = []
        self.current_task_id: Optional[str] = None
        self.running = False

    def start(self) -> None:
        """启动 Orchestrator，进入 query 循环"""
        self.running = True
        print(f"\n{'='*60}")
        print(f"Auto Coding Agent 系统已启动")
        print(f"{'='*60}")
        print("输入您的开发需求，或输入 'quit' 退出系统")
        print()

        while self.running:
            try:
                user_input = input("> ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ["quit", "exit", "q"]:
                    print("\n感谢使用 Auto Coding Agent，再见！")
                    self.running = False
                    break

                if user_input.lower() == "help":
                    self._print_help()
                    continue

                # 处理用户需求
                self._process_requirement(user_input)

            except KeyboardInterrupt:
                print("\n\n正在退出系统...")
                self.running = False
            except Exception as e:
                print(f"\n错误: {e}")
                print("请重新输入或输入 'quit' 退出")

    def _print_help(self) -> None:
        """打印帮助信息"""
        help_text = """
可用命令：
  - 输入您的开发需求开始任务
  - help - 显示此帮助信息
  - quit - 退出系统
  - status - 显示当前任务状态

示例需求：
  "帮我开发一个用户认证系统，包括注册、登录、Token管理"
  "开发一个博客系统，包含文章管理、评论功能"
"""
        print(help_text)

    def _process_requirement(self, requirement: str) -> None:
        """处理用户需求

        Args:
            requirement: 用户的需求描述
        """
        print(f"\n正在分析需求: {requirement[:50]}...")
        task_id = f"task_{uuid.uuid4().hex[:8]}"
        self.current_task_id = task_id

        # 创建任务记录
        task_record = {
            "task_id": task_id,
            "requirement": requirement,
            "status": "planning",
            "created_at": datetime.now().isoformat(),
        }
        self.task_history.append(task_record)

        print(f"任务已创建: {task_id}")
        print("\n" + "="*60)
        print("启动 Architect Agent 进行架构设计...")
        print("="*60 + "\n")

        # 启动 Architect Agent
        architect = ArchitectAgent(llm_client=self.llm_client)
        self.active_agents[architect.agent_id] = architect

        # 将需求发送给 Architect Agent
        try:
            result = architect.design(requirement=requirement, task_id=task_id)
            task_record["status"] = "completed" if result.get("approved") else "failed"
            task_record["result"] = result
        except Exception as e:
            task_record["status"] = "failed"
            task_record["error"] = str(e)
            print(f"\nArchitect Agent 执行失败: {e}")

        print("\n" + "="*60)
        print("架构设计流程结束")
        print("="*60 + "\n")

    def get_task_status(self, task_id: Optional[str] = None) -> dict:
        """获取任务状态

        Args:
            task_id: 任务 ID，默认获取当前任务

        Returns:
            任务状态信息
        """
        if task_id is None:
            task_id = self.current_task_id

        if not task_id:
            return {"status": "no_task", "message": "没有正在执行的任务"}

        for task in self.task_history:
            if task["task_id"] == task_id:
                return task

        return {"status": "not_found", "message": f"任务 {task_id} 不存在"}

    def stop_agent(self, agent_id: str) -> bool:
        """停止并销毁指定的 Agent

        Args:
            agent_id: Agent ID

        Returns:
            是否成功停止
        """
        if agent_id in self.active_agents:
            del self.active_agents[agent_id]
            return True
        return False

    def get_active_agents(self) -> list[dict]:
        """获取当前活跃的 Agent 列表

        Returns:
            Agent 信息列表
        """
        return [agent.to_json() for agent in self.active_agents.values()]

    def to_json(self) -> dict:
        """将 Orchestrator 状态转换为 JSON"""
        return {
            "orchestrator_id": self.agent_id,
            "current_task_id": self.current_task_id,
            "active_agents": self.get_active_agents(),
            "task_count": len(self.task_history),
            "running": self.running,
        }


def main():
    """主入口函数"""
    orchestrator = Orchestrator()
    orchestrator.start()


if __name__ == "__main__":
    main()
