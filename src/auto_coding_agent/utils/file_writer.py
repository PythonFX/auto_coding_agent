"""md 文件读写工具"""
import os
from datetime import datetime
from typing import Optional


class FileWriter:
    """文件写入工具类"""

    @staticmethod
    def write_md(file_path: str, content: str, overwrite: bool = True) -> bool:
        """写入 Markdown 文件

        Args:
            file_path: 文件路径
            content: 文件内容
            overwrite: 是否覆盖已存在的文件

        Returns:
            是否写入成功
        """
        if os.path.exists(file_path) and not overwrite:
            return False

        # 确保目录存在
        directory = os.path.dirname(file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        return True

    @staticmethod
    def read_md(file_path: str) -> Optional[str]:
        """读取 Markdown 文件

        Args:
            file_path: 文件路径

        Returns:
            文件内容，如果文件不存在返回 None
        """
        if not os.path.exists(file_path):
            return None

        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def append_md(file_path: str, content: str) -> bool:
        """追加内容到 Markdown 文件

        Args:
            file_path: 文件路径
            content: 追加的内容

        Returns:
            是否追加成功
        """
        directory = os.path.dirname(file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

        with open(file_path, "a", encoding="utf-8") as f:
            f.write(content)

        return True

    @staticmethod
    def create_design_doc(
        file_path: str,
        title: str,
        content: str,
        module_name: Optional[str] = None,
        task_name: Optional[str] = None,
        overwrite: bool = True,
    ) -> bool:
        """创建设计文档

        Args:
            file_path: 文件路径
            title: 文档标题
            content: 文档内容
            module_name: 模块名称
            task_name: 任务名称
            overwrite: 是否覆盖

        Returns:
            是否创建成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        header = f"""# {title}

"""
        if module_name or task_name:
            header += f"""**任务**: {task_name or 'N/A'} | **模块**: {module_name or 'N/A'} | **创建时间**: {now}

---
"""
        else:
            header += f"""**创建时间**: {now}

---
"""

        full_content = header + content
        return FileWriter.write_md(file_path, full_content, overwrite=overwrite)

    @staticmethod
    def create_readme(
        file_path: str,
        title: str,
        description: str,
        structure: str,
        usage: str,
    ) -> bool:
        """创建 README 文档

        Args:
            file_path: 文件路径
            title: 标题
            description: 项目描述
            structure: 项目结构
            usage: 使用说明

        Returns:
            是否创建成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        content = f"""# {title}

{description}

## 项目结构

{structure}

## 使用说明

{usage}

---
*最后更新: {now}*
"""
        return FileWriter.write_md(file_path, content, overwrite=True)

    @staticmethod
    def create_summary(
        file_path: str,
        task_name: str,
        task_description: str,
        modules_summary: str,
        statistics: str,
        overwrite: bool = True,
    ) -> bool:
        """创建开发总结文档

        Args:
            file_path: 文件路径
            task_name: 任务名称
            task_description: 任务描述
            modules_summary: 模块总结
            statistics: 统计信息
            overwrite: 是否覆盖

        Returns:
            是否创建成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        content = f"""# 开发任务总结

## 任务信息

- **任务名称**: {task_name}
- **任务描述**: {task_description}
- **完成时间**: {now}

## 模块开发总结

{modules_summary}

## 统计信息

{statistics}

---
*Auto Coding Agent 自动生成*
"""
        return FileWriter.write_md(file_path, content, overwrite=overwrite)

    @staticmethod
    def create_module_dev_doc(
        file_path: str,
        module_name: str,
        module_id: str,
        description: str,
        subtasks: list,
        api_specs: Optional[list] = None,
        db_models: Optional[list] = None,
        dependencies: Optional[list] = None,
        overwrite: bool = True,
    ) -> bool:
        """创建模块开发文档模板

        Args:
            file_path: 文件路径
            module_name: 模块名称
            module_id: 模块 ID
            description: 模块描述
            subtasks: 子任务列表
            api_specs: API 规范列表
            db_models: 数据库模型列表
            dependencies: 依赖模块列表
            overwrite: 是否覆盖

        Returns:
            是否创建成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        content_parts = [
            f"# {module_name} - 模块开发文档",
            f"",
            f"**模块 ID**: {module_id}",
            f"**创建时间**: {now}",
            f"",
            f"---",
            f"",
            f"## 1. 模块概述",
            f"",
            f"{description}",
            f"",
            f"## 2. 实现目标",
            f"",
        ]

        # 添加实现目标
        for i, subtask in enumerate(subtasks, 1):
            content_parts.append(f"{i}. **{subtask.get('name', '未命名')}**: {subtask.get('description', '')}")

        content_parts.append(f"")
        content_parts.append(f"## 3. 目录结构")

        # 目录结构
        module_dir = module_id.lower().replace("_", "-")
        content_parts.append(f"```")
        content_parts.append(f"src/")
        content_parts.append(f"  {module_dir}/")
        content_parts.append(f"    __init__.py")
        for subtask in subtasks:
            subtask_id = subtask.get('id', 'unknown')
            content_parts.append(f"    {subtask_id}.py")
            content_parts.append(f"    test_{subtask_id}.py")
        content_parts.append(f"```")
        content_parts.append(f"")

        # API 规范
        if api_specs:
            content_parts.append(f"## 4. API 接口规范")
            content_parts.append(f"")
            for api in api_specs:
                content_parts.append(f"### {api.get('method', 'GET')} {api.get('path', '/unknown')}")
                content_parts.append(f"")
                content_parts.append(f"**描述**: {api.get('description', '')}")
                content_parts.append(f"")
                if api.get('request_format'):
                    import json
                    content_parts.append(f"**请求格式**:")
                    content_parts.append(f"```json")
                    content_parts.append(json.dumps(api.get('request_format'), indent=2, ensure_ascii=False))
                    content_parts.append(f"```")
                if api.get('response_format'):
                    import json
                    content_parts.append(f"**响应格式**:")
                    content_parts.append(f"```json")
                    content_parts.append(json.dumps(api.get('response_format'), indent=2, ensure_ascii=False))
                    content_parts.append(f"```")
                content_parts.append(f"")

        # 数据库模型
        if db_models:
            content_parts.append(f"## 5. 数据库模型")
            content_parts.append(f"")
            for model in db_models:
                content_parts.append(f"### {model.get('name', 'UnknownModel')}")
                content_parts.append(f"")
                content_parts.append(f"**描述**: {model.get('description', '')}")
                content_parts.append(f"")
                content_parts.append(f"**字段**:")
                for field in model.get('fields', []):
                    field_name = field.get('name', '')
                    field_type = field.get('type', 'Any')
                    field_desc = field.get('description', '')
                    field_required = field.get('required', False)
                    required_str = "(必填)" if field_required else "(可选)"
                    content_parts.append(f"- `{field_name}`: `{field_type}` {required_str} - {field_desc}")
                content_parts.append(f"")

        # 依赖关系
        if dependencies:
            content_parts.append(f"## 6. 依赖关系")
            content_parts.append(f"")
            content_parts.append(f"**依赖模块**: {', '.join(dependencies) if dependencies else '无'}")
            content_parts.append(f"")

        # 开发进度
        content_parts.append(f"## 7. 开发进度")
        content_parts.append(f"")
        content_parts.append(f"| 子任务 | 状态 | 完成时间 | 备注 |")
        content_parts.append(f"|--------|------|----------|------|")
        for subtask in subtasks:
            subtask_name = subtask.get('name', '未命名')
            content_parts.append(f"| {subtask_name} | ⏳ 待开发 | - | - |")
        content_parts.append(f"")

        content_parts.append(f"---")
        content_parts.append(f"*Auto Coding Agent 自动生成*")

        content = "\n".join(content_parts)
        return FileWriter.write_md(file_path, content, overwrite=overwrite)

    @staticmethod
    def create_subtask_dev_doc(
        file_path: str,
        subtask_name: str,
        subtask_id: str,
        description: str,
        api_path: Optional[str] = None,
        api_method: Optional[str] = None,
        request_format: Optional[dict] = None,
        response_format: Optional[dict] = None,
        dependencies: Optional[list] = None,
        overwrite: bool = True,
    ) -> bool:
        """创建子任务开发文档模板

        Args:
            file_path: 文件路径
            subtask_name: 子任务名称
            subtask_id: 子任务 ID
            description: 子任务描述
            api_path: API 路径
            api_method: API 方法
            request_format: 请求格式
            response_format: 响应格式
            dependencies: 依赖列表
            overwrite: 是否覆盖

        Returns:
            是否创建成功
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        content_parts = [
            f"# {subtask_name} - 子任务开发文档",
            f"",
            f"**子任务 ID**: {subtask_id}",
            f"**创建时间**: {now}",
            f"",
            f"---",
            f"",
            f"## 1. 任务概述",
            f"",
            f"{description}",
            f"",
        ]

        # API 信息
        if api_path:
            content_parts.append(f"## 2. API 接口")
            content_parts.append(f"")
            content_parts.append(f"**路径**: {api_method or 'GET'} {api_path}")
            content_parts.append(f"")
            if request_format:
                import json
                content_parts.append(f"**请求格式**:")
                content_parts.append(f"```json")
                content_parts.append(json.dumps(request_format, indent=2, ensure_ascii=False))
                content_parts.append(f"```")
                content_parts.append(f"")
            if response_format:
                import json
                content_parts.append(f"**响应格式**:")
                content_parts.append(f"```json")
                content_parts.append(json.dumps(response_format, indent=2, ensure_ascii=False))
                content_parts.append(f"```")
                content_parts.append(f"")

        # 依赖
        if dependencies:
            content_parts.append(f"## 3. 依赖关系")
            content_parts.append(f"")
            content_parts.append(f"**依赖子任务**: {', '.join(dependencies)}")
            content_parts.append(f"")

        # 实现检查清单
        content_parts.append(f"## 4. 实现检查清单")
        content_parts.append(f"")
        content_parts.append(f"- [ ] 需求理解确认")
        content_parts.append(f"- [ ] 数据模型设计")
        content_parts.append(f"- [ ] 核心逻辑实现")
        content_parts.append(f"- [ ] 单元测试编写")
        content_parts.append(f"- [ ] 代码自测通过")
        content_parts.append(f"- [ ] 文档更新")
        content_parts.append(f"")

        content_parts.append(f"---")
        content_parts.append(f"*Auto Coding Agent 自动生成*")

        content = "\n".join(content_parts)
        return FileWriter.write_md(file_path, content, overwrite=overwrite)
