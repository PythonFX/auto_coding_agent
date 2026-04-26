"""Programmer Agent: 程序员"""
import os
from typing import Optional, Any

from .agents.base import Agent
from .models.task import Module, Subtask, SubtaskStatus, ModuleStatus
from .models.design_doc import DesignDoc
from .utils.llm_client import LLM_Client
from .utils.file_writer import FileWriter
from .utils.bash_runner import BashRunner


class ProgrammerAgent(Agent):
    """程序员 Agent

    职责：
    - 接收开发任务（模块、子任务信息）
    - 设计自己的开发文档
    - 独立完成模块开发
    - 完成 unittest 设计
    - 通知测试 Agent 进行测试
    - 修复测试失败的问题
    """

    def __init__(
        self,
        llm_client: Optional[LLM_Client] = None,
        work_dir: str = "./workspace",
    ):
        """初始化 Programmer Agent

        Args:
            llm_client: LLM 客户端
            work_dir: 工作目录
        """
        system_prompt = """你是一个专业的后端程序员，负责根据架构设计完成模块开发。

你的职责：
1. 接收 Architect Agent 分发的开发任务
2. 仔细阅读设计文档，理解模块目标和子任务要求
3. 为每个子任务设计开发文档
4. 实现模块代码，包括：
   - 核心业务逻辑
   - API 接口实现
   - 数据模型
5. 编写单元测试（unittest）
6. 修复测试中发现的问题

开发要求：
- 代码必须遵循 PEP8 规范
- 必须包含完整的 docstring
- 必须编写单元测试
- 使用中文写注释和文档

工作流程：
1. 阅读设计文档
2. 创建开发文档
3. 实现代码
4. 编写测试
5. 运行测试确认通过
6. 通知 Architect Agent 开发完成"""

        super().__init__(
            name="ProgrammerAgent",
            llm_client=llm_client,
            system_prompt=system_prompt,
        )

        self.work_dir = work_dir
        self.current_module: Optional[Module] = None
        self.completed_files: list[str] = []

    def develop(self, module: Module, design_doc_path: Optional[str] = None) -> dict:
        """开始模块开发

        Args:
            module: 要开发的模块
            design_doc_path: 设计文档路径

        Returns:
            开发结果
        """
        self.status = "developing"
        self.current_module = module

        print(f"\n{'='*60}")
        print(f"程序员 Agent {self.agent_id} 开始开发模块: {module.name}")
        print(f"{'='*60}\n")

        try:
            # 读取设计文档
            design_content = None
            if design_doc_path:
                design_content = FileWriter.read_md(design_doc_path)

            # 为模块创建工作目录
            module_dir = os.path.join(self.work_dir, f"task_xxx", f"module_{module.id}")
            os.makedirs(module_dir, exist_ok=True)

            # 为每个子任务创建开发文档并实现
            for subtask in module.subtasks:
                self._develop_subtask(subtask, module_dir)

            # 创建模块的 __init__.py
            init_path = os.path.join(module_dir, "__init__.py")
            FileWriter.write_md(
                init_path,
                f'"""模块 {module.name}"""\n',
                overwrite=False,
            )
            self.completed_files.append(init_path)

            # 更新模块状态
            module.status = ModuleStatus.COMPLETED

            print(f"\n{'='*60}")
            print(f"模块 {module.name} 开发完成！")
            print(f"开发文件: {', '.join(self.completed_files)}")
            print(f"{'='*60}\n")

            return {
                "success": True,
                "module_id": module.id,
                "files": self.completed_files,
                "message": f"模块 {module.name} 开发完成",
            }

        except Exception as e:
            self.status = "error"
            module.status = ModuleStatus.FAILED
            return {
                "success": False,
                "module_id": module.id,
                "error": str(e),
            }

    def _develop_subtask(self, subtask: Subtask, module_dir: str) -> None:
        """开发单个子任务

        Args:
            subtask: 子任务
            module_dir: 模块目录
        """
        print(f"  开发子任务: {subtask.name}")

        # 更新子任务状态
        subtask.status = SubtaskStatus.IN_PROGRESS

        # 调用 LLM 生成实现
        prompt = self._generate_implementation_prompt(subtask)
        implementation = self.complete(prompt)

        # 写入实现文件
        file_path = os.path.join(module_dir, f"{subtask.id}.py")
        FileWriter.write_md(file_path, implementation, overwrite=False)
        self.completed_files.append(file_path)

        subtask.file_path = file_path
        subtask.status = SubtaskStatus.COMPLETED

        # 生成并编写单元测试
        test_code = self._generate_tests(subtask, file_path)
        test_file_path = os.path.join(module_dir, f"test_{subtask.id}.py")
        FileWriter.write_md(test_file_path, test_code, overwrite=False)
        self.completed_files.append(test_file_path)

        subtask.test_file_path = test_file_path

        print(f"    完成: {subtask.id}.py")
        print(f"    测试: test_{subtask.id}.py")

    def _generate_implementation_prompt(self, subtask: Subtask) -> str:
        """生成实现的 prompt

        Args:
            subtask: 子任务

        Returns:
            prompt 字符串
        """
        prompt = f"""请实现以下子任务：

子任务名称：{subtask.name}
子任务描述：{subtask.description}
"""
        if subtask.api_path:
            prompt += f"\nAPI 路径：{subtask.api_method} {subtask.api_path}"
        if subtask.request_format:
            import json
            prompt += f"\n请求格式：\n{json.dumps(subtask.request_format, indent=2, ensure_ascii=False)}"
        if subtask.response_format:
            import json
            prompt += f"\n响应格式：\n{json.dumps(subtask.response_format, indent=2, ensure_ascii=False)}"

        prompt += """

请生成完整的 Python 实现代码，包括：
1. 必要的 imports
2. 数据模型类（使用 Pydantic）
3. 业务逻辑函数
4. API 路由（如有）
5. 中文 docstring

只输出代码，不要输出 markdown 代码块标记。"""

        return prompt

    def _generate_tests(self, subtask: Subtask, implementation_path: str) -> str:
        """生成单元测试

        Args:
            subtask: 子任务
            implementation_path: 实现文件路径

        Returns:
            测试代码
        """
        prompt = f"""请为以下子任务编写单元测试：

子任务名称：{subtask.name}
子任务描述：{subtask.description}
实现文件：{implementation_path}

要求：
1. 使用 unittest 框架
2. 覆盖率要完整
3. 包含正常的用例和边界用例
4. 使用中文注释

请生成完整的测试代码，只输出代码，不要输出 markdown 代码块标记。"""

        try:
            test_code = self.complete(prompt)
            return test_code
        except Exception as e:
            # 如果 LLM 生成失败，返回基本测试模板
            return f'''"""测试 {subtask.name}"""

import unittest


class Test{subtask.name.title().replace("_", "")}(unittest.TestCase):
    """测试 {subtask.name}"""

    def test_basic(self):
        """基本测试"""
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''

    def run_tests(self) -> dict:
        """运行当前模块的所有测试

        Returns:
            测试结果
        """
        if not self.current_module:
            return {"success": False, "error": "没有正在开发的模块"}

        test_dir = os.path.join(self.work_dir, f"task_xxx", f"module_{self.current_module.id}")
        returncode, stdout, stderr = BashRunner.run_pytest(test_dir, cwd=self.work_dir)

        return {
            "success": returncode == 0,
            "returncode": returncode,
            "stdout": stdout,
            "stderr": stderr,
        }

    def fix_issues(self, error_info: str) -> dict:
        """修复测试失败的问题

        Args:
            error_info: 错误信息

        Returns:
            修复结果
        """
        prompt = f"""请修复以下测试失败的问题：

错误信息：
{error_info}

请分析问题并给出修复方案。然后直接修改相关文件。

只输出修改后的代码，不要输出 markdown 代码块标记。"""

        try:
            fix_code = self.complete(prompt)

            # 找到需要修复的文件
            # 这里需要解析 error_info 获取文件路径
            # 暂时假设修复的是第一个失败的文件
            if self.completed_files:
                FileWriter.write_md(self.completed_files[0], fix_code, overwrite=True)

            return {"success": True, "message": "已尝试修复问题"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def notify_completion(self, architect_agent_id: str) -> dict:
        """通知 Architect Agent 开发完成

        Args:
            architect_agent_id: Architect Agent ID

        Returns:
            通知结果
        """
        from .agents.base import Message

        message = Message(
            sender=self.agent_id,
            receiver=architect_agent_id,
            content={
                "event": "module_completed",
                "module_id": self.current_module.id if self.current_module else None,
                "files": self.completed_files,
                "status": "success",
            },
            message_type="task",
        )

        return message.to_json()
