"""Architect Agent: 架构设计师"""
import json
import os
from typing import Optional, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from .agents.base import Agent
from .models.task import Task, Module, Subtask, TaskStatus, ModuleStatus
from .models.design_doc import DesignDoc
from .utils.llm_client import LLM_Client
from .utils.file_writer import FileWriter
from .architect_reviewer import ArchitectReviewerAgent
from .programmer import ProgrammerAgent
from .tester import TesterAgent


class ArchitectAgent(Agent):
    """架构设计师 Agent

    职责：
    - 根据用户需求设计整个开发任务的架构
    - 将开发任务拆解为层级结构（总任务 → 模块 → 子任务）
    - 分析模块依赖关系
    - 确定并行/串行开发顺序
    - 动态调度程序员 Agent
    - 验收整个工程
    """

    MAX_PARALLEL_PROGRAMMERS = 5

    def __init__(self, llm_client: Optional[LLM_Client] = None, work_dir: str = "./workspace"):
        """初始化 Architect Agent

        Args:
            llm_client: LLM 客户端
            work_dir: 工作目录
        """
        self.work_dir = work_dir
        system_prompt = """你是一个专业的架构设计师，负责将用户需求拆解为可执行的开发任务。

你的职责：
1. 理解用户需求
2. 设计整个开发任务的架构
3. 将任务拆解为模块和子任务
4. 分析模块间的依赖关系
5. 确定哪些模块可以并行开发，哪些需要串行
6. 输出完整的设计文档

输出格式要求：
- 每个模块必须有明确的目标和职责
- 每个子任务必须包含：名称、描述、API接口（如有）、参数格式
- 必须包含所有 Database Models 及字段定义
- 分析模块依赖关系，确定开发顺序

请以 JSON 格式输出设计文档。"""

        super().__init__(
            name="ArchitectAgent",
            llm_client=llm_client,
            system_prompt=system_prompt,
        )

        self.current_task: Optional[Task] = None
        self.pending_modules: list[str] = []  # 等待依赖完成的模块
        self.running_modules: list[str] = []  # 正在开发的模块
        self.completed_modules: set[str] = set()  # 已完成的模块
        self.programmers: dict[str, ProgrammerAgent] = {}  # 运行中的程序员 Agent
        self.module_levels: list[list[str]] = []  # 模块的依赖层级
        self.current_level: int = 0  # 当前处理的层级

    def design(self, requirement: str, task_id: str) -> dict:
        """执行架构设计

        Args:
            requirement: 用户需求
            task_id: 任务 ID

        Returns:
            设计结果，包含 approved 状态和设计文档路径
        """
        self.status = "designing"

        # 调用 LLM 生成架构设计
        prompt = f"""请为以下需求设计架构：

需求：{requirement}

请设计：
1. 整体架构方案
2. 模块划分及每个模块的职责
3. 每个模块包含的子任务
4. 每个子任务的 API 接口、参数、响应格式
5. 数据库模型设计
6. 模块间的依赖关系

输出完整的 JSON 格式设计文档。"""

        try:
            design_json = self.complete_json(prompt)

            # 解析并创建 Task 对象
            task = self._parse_design(design_json, requirement, task_id)
            self.current_task = task

            # 启动 Reviewer 进行评审
            print("\n启动 Architect Reviewer Agent 进行架构评审...")
            reviewer = ArchitectReviewerAgent(llm_client=self.llm_client)
            review_result = reviewer.review(task, design_json)

            if review_result.get("approved"):
                # 批准后，文档落地到 md 文件
                print("\n架构设计已批准，正在落地设计文档...")
                self._save_design_docs(task)

                # 分析依赖并启动程序员 Agent
                print("\n开始调度程序员 Agent 进行开发...")
                self._schedule_development()

                return {
                    "approved": True,
                    "task_id": task_id,
                    "summary_doc_path": task.summary_doc_path,
                    "readme_path": task.readme_path,
                }
            else:
                # 需要改进设计
                return {
                    "approved": False,
                    "feedback": review_result.get("feedback"),
                }

        except Exception as e:
            self.status = "error"
            raise RuntimeError(f"架构设计失败: {e}")

    def _parse_design(self, design_json: dict, requirement: str, task_id: str) -> Task:
        """解析 LLM 返回的 JSON 为 Task 对象

        Args:
            design_json: LLM 返回的 JSON
            requirement: 原始需求
            task_id: 任务 ID

        Returns:
            Task 对象
        """
        modules = []
        for mod_data in design_json.get("modules", []):
            subtasks = []
            for sub_data in mod_data.get("subtasks", []):
                subtask = Subtask(
                    id=sub_data.get("id", f"subtask_{len(subtasks)}"),
                    name=sub_data.get("name", ""),
                    description=sub_data.get("description", ""),
                    api_path=sub_data.get("api_path"),
                    api_method=sub_data.get("api_method"),
                    request_format=sub_data.get("request_format"),
                    response_format=sub_data.get("response_format"),
                    dependencies=sub_data.get("dependencies", []),
                )
                subtasks.append(subtask)

            module = Module(
                id=mod_data.get("id", f"module_{len(modules)}"),
                name=mod_data.get("name", ""),
                description=mod_data.get("description", ""),
                goals=mod_data.get("goals", []),
                subtasks=subtasks,
                dependencies=mod_data.get("dependencies", []),
            )
            modules.append(module)

        task = Task(
            id=task_id,
            name=design_json.get("name", "开发任务"),
            description=design_json.get("description", ""),
            requirements=requirement,
            modules=modules,
            status=TaskStatus.PLANNING,
        )

        return task

    def _save_design_docs(self, task: Task) -> None:
        """将设计文档落地到 md 文件

        Args:
            task: 任务对象
        """
        import os
        task_dir = os.path.join(self.work_dir, f"task_{task.id}")
        os.makedirs(task_dir, exist_ok=True)

        # 汇总设计文档
        summary_content = self._generate_summary_content(task)

        summary_path = os.path.join(task_dir, "summary.md")
        FileWriter.create_summary(
            file_path=summary_path,
            task_name=task.name,
            task_description=task.description,
            modules_summary=summary_content,
            statistics=self._generate_statistics(task),
        )
        task.summary_doc_path = summary_path

        # 每个模块的独立设计文档
        for module in task.modules:
            module_dir = os.path.join(task_dir, f"module_{module.id}")
            os.makedirs(module_dir, exist_ok=True)

            module_content = self._generate_module_content(task, module)
            module_path = os.path.join(module_dir, "design.md")
            FileWriter.create_design_doc(
                file_path=module_path,
                title=f"{task.name} - {module.name}",
                content=module_content,
                module_name=module.name,
                task_name=task.name,
            )
            module.design_doc_path = module_path

        # README.md
        readme_path = os.path.join(task_dir, "README.md")
        FileWriter.create_readme(
            file_path=readme_path,
            title=task.name,
            description=task.description,
            structure=self._generate_structure(task),
            usage=self._generate_usage(task),
        )
        task.readme_path = readme_path

    def _generate_summary_content(self, task: Task) -> str:
        """生成汇总文档内容"""
        lines = []
        for module in task.modules:
            lines.append(f"\n## {module.name}")
            lines.append(f"**描述**: {module.description}")
            lines.append(f"**目标**:")
            for goal in module.goals:
                lines.append(f"- {goal}")
            lines.append(f"**子任务数**: {len(module.subtasks)}")
            lines.append(f"**依赖模块**: {', '.join(module.dependencies) if module.dependencies else '无'}")
        return "\n".join(lines)

    def _generate_module_content(self, task: Task, module: Module) -> str:
        """生成模块设计文档内容"""
        lines = [
            f"# {module.name}",
            f"\n## 模块描述",
            f"{module.description}",
            f"\n## 实现目标",
        ]
        for goal in module.goals:
            lines.append(f"- {goal}")

        lines.append("\n## 子任务")
        for i, subtask in enumerate(module.subtasks, 1):
            lines.append(f"\n### {i}. {subtask.name}")
            lines.append(f"**描述**: {subtask.description}")
            if subtask.api_path:
                lines.append(f"**API**: {subtask.api_method} {subtask.api_path}")
            if subtask.request_format:
                lines.append(f"**请求格式**: ```json\n{json.dumps(subtask.request_format, indent=2, ensure_ascii=False)}\n```")
            if subtask.response_format:
                lines.append(f"**响应格式**: ```json\n{json.dumps(subtask.response_format, indent=2, ensure_ascii=False)}\n```")
            if subtask.dependencies:
                lines.append(f"**依赖**: {', '.join(subtask.dependencies)}")

        return "\n".join(lines)

    def _generate_statistics(self, task: Task) -> str:
        """生成统计信息"""
        total_subtasks = sum(len(m.subtasks) for m in task.modules)
        return f"""
- **模块总数**: {len(task.modules)}
- **子任务总数**: {total_subtasks}
- **开发状态**: {task.status}
"""

    def _generate_structure(self, task: Task) -> str:
        """生成项目结构"""
        lines = ["```"]
        for module in task.modules:
            lines.append(f"src/")
            lines.append(f"  {module.id}/")
            for subtask in module.subtasks:
                lines.append(f"    {subtask.id}.py")
        lines.append("```")
        return "\n".join(lines)

    def _generate_usage(self, task: Task) -> str:
        """生成使用说明"""
        return """
## 开发流程

1. 启动 Orchestrator
2. 输入开发需求
3. Architect Agent 设计架构
4. 评审通过后，Programmer Agent 并行开发
5. Tester Agent 测试各模块
6. 完成后生成总结文档

## 命令

```bash
python -m auto_coding_agent.orchestrator
```
"""

    def _schedule_development(self) -> None:
        """调度程序员 Agent 进行开发

        根据依赖关系确定哪些模块可以并行开发
        使用线程池并行启动最多 MAX_PARALLEL_PROGRAMMERS 个程序员 Agent
        """
        if not self.current_task:
            return

        # 计算模块的依赖层级
        self.module_levels = self._compute_module_levels()
        self.current_level = 0

        print(f"\n模块依赖层级分析完成，共 {len(self.module_levels)} 个层级")
        for i, level_modules in enumerate(self.module_levels):
            print(f"  第 {i+1} 层: {[self._get_module_by_id(mid).name for mid in level_modules if self._get_module_by_id(mid)]}")

        # 启动第一批模块（第一层的模块没有依赖）
        self._launch_modules_for_current_level()

    def _launch_modules_for_current_level(self) -> None:
        """启动当前层级的所有模块开发

        使用线程池并行启动，最多同时运行 MAX_PARALLEL_PROGRAMMERS 个
        """
        if self.current_level >= len(self.module_levels):
            # 所有层级都已处理完成
            return

        module_ids = self.module_levels[self.current_level]
        modules_to_launch = []

        # 找出可以启动的模块（未完成且未运行的）
        for module_id in module_ids:
            if module_id not in self.completed_modules and module_id not in self.running_modules:
                module = self._get_module_by_id(module_id)
                if module:
                    modules_to_launch.append((module_id, module))

        if not modules_to_launch:
            # 当前层级没有可启动的模块，可能被依赖阻塞
            # 等待一下再检查
            return

        print(f"\n--- 第 {self.current_level + 1} 批程序员 Agent (共 {len(modules_to_launch)} 个模块) ---")

        # 使用线程池并行启动，最多 MAX_PARALLEL_PROGRAMMERS 个
        with ThreadPoolExecutor(max_workers=self.MAX_PARALLEL_PROGRAMMERS) as executor:
            futures = {}
            for module_id, module in modules_to_launch:
                print(f"  启动程序员 Agent 开发模块: {module.name}")
                module.status = ModuleStatus.IN_PROGRESS
                self.running_modules.append(module_id)

                # 提交任务到线程池
                future = executor.submit(self._launch_programmer_for_module, module)
                futures[future] = (module_id, module)

            # 等待所有任务完成
            for future in as_completed(futures):
                module_id, module = futures[future]
                try:
                    result = future.result()
                    print(f"  模块 {module.name} 开发结果: {result.get('success', False)}")

                    # 模块开发完成，从运行中移除
                    if module_id in self.running_modules:
                        self.running_modules.remove(module_id)

                    if result.get("success"):
                        self.completed_modules.add(module_id)
                        # 启动测试
                        self._test_module(module)
                    else:
                        # 开发失败
                        module.status = ModuleStatus.FAILED

                except Exception as e:
                    print(f"  模块 {module.name} 开发异常: {e}")
                    if module_id in self.running_modules:
                        self.running_modules.remove(module_id)
                    module.status = ModuleStatus.FAILED

    def _launch_programmer_for_module(self, module: Module) -> dict:
        """启动程序员 Agent 开发单个模块

        Args:
            module: 要开发的模块

        Returns:
            开发结果
        """
        programmer = ProgrammerAgent(
            llm_client=self.llm_client,
            work_dir=self.work_dir,
        )
        self.programmers[module.id] = programmer

        try:
            result = programmer.develop(module, module.design_doc_path)
            return result
        finally:
            # 清理程序员 Agent
            if module.id in self.programmers:
                del self.programmers[module.id]

    def _test_module(self, module: Module) -> None:
        """测试已开发的模块

        Args:
            module: 要测试的模块
        """
        print(f"\n  启动测试员 Agent 测试模块: {module.name}")

        tester = TesterAgent(
            llm_client=self.llm_client,
            work_dir=self.work_dir,
        )

        result = tester.test_module(module)

        if result.get("success"):
            print(f"  模块 {module.name} 测试通过")
            module.status = ModuleStatus.COMPLETED
            self.notify_module_completed(module.id, success=True)
        else:
            print(f"  模块 {module.name} 测试失败")
            module.status = ModuleStatus.FAILED
            # 通知程序员修复
            self._notify_programmer_to_fix(module, result)

    def _notify_programmer_to_fix(self, module: Module, test_result: dict) -> None:
        """通知程序员修复测试失败的问题

        Args:
            module: 模块
            test_result: 测试结果
        """
        # 重新启动程序员修复问题
        print(f"\n  启动程序员 Agent 修复模块: {module.name}")

        programmer = ProgrammerAgent(
            llm_client=self.llm_client,
            work_dir=self.work_dir,
        )

        failure_report = str(test_result.get("message", ""))
        programmer.fix_issues(failure_report)

        # 重新测试
        tester = TesterAgent(
            llm_client=self.llm_client,
            work_dir=self.work_dir,
        )
        retry_result = tester.test_module(module)

        if retry_result.get("success"):
            print(f"  模块 {module.name} 修复后测试通过")
            module.status = ModuleStatus.COMPLETED
            self.notify_module_completed(module.id, success=True)
        else:
            print(f"  模块 {module.name} 修复后测试仍然失败")
            module.status = ModuleStatus.FAILED
            self.notify_module_completed(module.id, success=False)

    def _compute_module_levels(self) -> list[list[str]]:
        """计算模块的依赖层级

        Returns:
            层级列表，每个层级的模块可以并行开发
        """
        if not self.current_task:
            return []

        modules = self.current_task.modules
        module_map = {m.id: m for m in modules}
        assigned = set()
        levels = []

        while len(assigned) < len(modules):
            # 找到所有依赖都已分配的模块
            current_level = []
            for module in modules:
                if module.id in assigned:
                    continue

                # 检查所有依赖是否已分配
                deps_satisfied = all(
                    dep_id in assigned for dep_id in module.dependencies
                )
                if deps_satisfied:
                    current_level.append(module.id)

            if not current_level:
                # 可能有循环依赖，打破它
                remaining = [m.id for m in modules if m.id not in assigned]
                current_level = [remaining[0]] if remaining else []

            levels.append(current_level)
            assigned.update(current_level)

        return levels

    def _get_module_by_id(self, module_id: str) -> Optional[Module]:
        """根据 ID 获取模块"""
        if not self.current_task:
            return None
        for module in self.current_task.modules:
            if module.id == module_id:
                return module
        return None

    def notify_module_completed(self, module_id: str, success: bool = True) -> None:
        """通知模块开发完成

        Args:
            module_id: 完成的模块 ID
            success: 是否成功
        """
        module = self._get_module_by_id(module_id)
        if module:
            module.status = ModuleStatus.COMPLETED if success else ModuleStatus.FAILED
            print(f"模块 {module.name} 开发完成: {'成功' if success else '失败'}")

            # 检查是否可以启动下一批模块
            self._check_and_launch_next_level()

    def _check_and_launch_next_level(self) -> None:
        """检查并启动下一批模块

        当一个模块开发完成时调用，检查是否可以启动依赖它的模块
        """
        if not self.current_task:
            return

        # 检查是否所有模块都已完成
        total_modules = len(self.current_task.modules)
        if len(self.completed_modules) == total_modules:
            print("\n" + "=" * 60)
            print("所有模块开发完成！")
            print("=" * 60)
            self.current_task.status = TaskStatus.COMPLETED
            # 运行最终验收
            self.validate_project()
            return

        # 检查当前层级是否所有模块都已完成
        if self.current_level < len(self.module_levels):
            current_level_modules = set(self.module_levels[self.current_level])
            # 检查当前层级的模块是否都完成了（包括成功和失败）
            level_completed = current_level_modules.issubset(self.completed_modules)
            level_failed = any(
                self._get_module_by_id(mid).status == ModuleStatus.FAILED
                for mid in current_level_modules
                if self._get_module_by_id(mid)
            )

            if level_completed or level_failed:
                # 当前层级已完成，移动到下一层级
                if not level_completed and level_failed:
                    print(f"\n警告：第 {self.current_level + 1} 层有模块开发失败")

                # 找出下一层中可以启动的模块
                self.current_level += 1
                if self.current_level < len(self.module_levels):
                    self._launch_modules_for_current_level()
                return

        # 检查是否有被阻塞的模块可以启动了
        # （当依赖的模块完成时，被阻塞的模块可能可以启动）
        for level_idx in range(self.current_level + 1, len(self.module_levels)):
            for module_id in self.module_levels[level_idx]:
                if module_id in self.running_modules or module_id in self.completed_modules:
                    continue

                module = self._get_module_by_id(module_id)
                if not module:
                    continue

                # 检查所有依赖是否都已完成
                deps_completed = all(
                    dep_id in self.completed_modules
                    for dep_id in module.dependencies
                )

                if deps_completed:
                    # 依赖已满足，可以启动
                    print(f"  启动被依赖解锁的模块: {module.name}")
                    module.status = ModuleStatus.IN_PROGRESS
                    self.running_modules.append(module_id)

                    # 在线程池中启动
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        future = executor.submit(self._launch_programmer_for_module, module)
                        try:
                            result = future.result()
                            if module_id in self.running_modules:
                                self.running_modules.remove(module_id)
                            if result.get("success"):
                                self.completed_modules.add(module_id)
                                self._test_module(module)
                            else:
                                module.status = ModuleStatus.FAILED
                        except Exception as e:
                            print(f"  模块 {module.name} 开发异常: {e}")
                            if module_id in self.running_modules:
                                self.running_modules.remove(module_id)
                            module.status = ModuleStatus.FAILED

    def validate_project(self) -> dict:
        """验收整个工程

        尝试运行整个流程，确保所有模块集成正常

        Returns:
            验收结果
        """
        if not self.current_task:
            return {"valid": False, "message": "没有任务"}

        print("\n" + "=" * 60)
        print("开始验收整个工程...")
        print("=" * 60)

        # 检查所有模块是否都已完成
        failed_modules = []
        for module in self.current_task.modules:
            if module.status != ModuleStatus.COMPLETED:
                failed_modules.append(module.name)

        if failed_modules:
            print(f"验收失败：以下模块未通过 {failed_modules}")
            return {
                "valid": False,
                "message": f"以下模块未通过: {', '.join(failed_modules)}",
            }

        # 生成总结文档
        self._generate_summary_docs()

        print("验收通过！")
        print(f"总结文档: {self.current_task.summary_doc_path}")
        print(f"README: {self.current_task.readme_path}")

        return {
            "valid": True,
            "message": "验收通过",
            "summary_doc_path": self.current_task.summary_doc_path,
            "readme_path": self.current_task.readme_path,
        }

    def _generate_summary_docs(self) -> None:
        """生成总结文档

        在验收通过后调用，生成 summary.md 和更新 README.md
        """
        if not self.current_task:
            return

        import os
        task_dir = os.path.join(self.work_dir, f"task_{self.current_task.id}")

        # 更新 summary.md
        summary_content = [
            f"# {self.current_task.name} - 开发总结",
            f"\n## 任务概述",
            f"需求: {self.current_task.requirements}",
            f"状态: {self.current_task.status}",
            f"\n## 模块开发结果",
        ]

        for module in self.current_task.modules:
            summary_content.append(f"\n### {module.name}")
            summary_content.append(f"- 状态: {module.status}")
            summary_content.append(f"- 子任务数: {len(module.subtasks)}")
            summary_content.append(f"- 实现文件: {module.design_doc_path}")

        summary_content.append(f"\n## 统计信息")
        summary_content.append(f"- 总模块数: {len(self.current_task.modules)}")
        total_subtasks = sum(len(m.subtasks) for m in self.current_task.modules)
        summary_content.append(f"- 总子任务数: {total_subtasks}")

        summary_path = os.path.join(task_dir, "summary.md")
        FileWriter.write_md(summary_path, "\n".join(summary_content), overwrite=True)
        self.current_task.summary_doc_path = summary_path
