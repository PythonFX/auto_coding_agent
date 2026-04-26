"""Architect Reviewer Agent: 架构评审师"""
from typing import Optional, Any

from .agents.base import Agent
from .models.task import Task
from .utils.llm_client import LLM_Client


class ArchitectReviewerAgent(Agent):
    """架构评审师 Agent

    职责：
    - Review 架构设计师的设计方案
    - 发现潜在问题和改进点
    - 返回反馈给 Architect Agent 改进
    - 如果设计相对满意，则批准架构设计
    """

    def __init__(self, llm_client: Optional[LLM_Client] = None):
        """初始化 Architect Reviewer Agent

        Args:
            llm_client: LLM 客户端
        """
        system_prompt = """你是一个专业的架构评审师，负责评审架构设计方案。

评审要点：
1. 模块划分是否合理，职责是否清晰
2. 子任务划分是否恰当，粒度是否适中
3. API 接口设计是否规范
4. 数据库模型设计是否合理
5. 模块依赖关系是否正确
6. 是否存在潜在的性能、安全、可扩展性问题

评审标准：
- 如果设计有严重问题（如循环依赖、职责不清），返回 approved=false 和具体改进建议
- 如果设计基本合理但有小问题，返回 approved=true 和优化建议
- 如果设计优秀，返回 approved=true 和表扬

请以 JSON 格式输出评审结果：
{
  "approved": true/false,
  "score": 1-10,
  "issues": ["问题1", "问题2"],
  "suggestions": ["建议1", "建议2"],
  "feedback": "综合反馈"
}"""

        super().__init__(
            name="ArchitectReviewerAgent",
            llm_client=llm_client,
            system_prompt=system_prompt,
        )

    def review(self, task: Task, design_json: dict) -> dict:
        """执行架构评审

        Args:
            task: 任务对象
            design_json: 设计方案 JSON

        Returns:
            评审结果
        """
        self.status = "reviewing"

        # 构建评审 prompt
        import json
        prompt = f"""请评审以下架构设计方案：

任务名称：{task.name}
任务描述：{task.description}
需求：{task.requirements}

设计方案：
{json.dumps(design_json, indent=2, ensure_ascii=False)}

请进行全面评审并输出 JSON 格式的评审结果。"""

        try:
            result = self.complete_json(prompt)

            # 解析评审结果
            approved = result.get("approved", False)
            score = result.get("score", 5)

            if approved:
                self.status = "approved"
                print(f"\n架构评审通过！评分: {score}/10")
                if result.get("suggestions"):
                    print("优化建议:")
                    for suggestion in result["suggestions"]:
                        print(f"  - {suggestion}")
            else:
                self.status = "rejected"
                print(f"\n架构评审未通过，需要改进。评分: {score}/10")
                print("发现的问题:")
                for issue in result.get("issues", []):
                    print(f"  - {issue}")

            return result

        except Exception as e:
            self.status = "error"
            raise RuntimeError(f"架构评审失败: {e}")

    def review_module(self, module: Any) -> dict:
        """评审单个模块

        Args:
            module: 模块对象

        Returns:
            评审结果
        """
        prompt = f"""请评审以下模块设计：

模块名称：{module.name}
模块描述：{module.description}
实现目标：{', '.join(module.goals) if module.goals else '无'}
子任务数：{len(module.subtasks) if hasattr(module, 'subtasks') else 0}
依赖模块：{', '.join(module.dependencies) if hasattr(module, 'dependencies') else '无'}

请评估该模块设计是否合理。"""

        try:
            return self.complete_json(prompt)
        except Exception as e:
            raise RuntimeError(f"模块评审失败: {e}")
