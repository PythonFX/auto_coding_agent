"""数据模型测试"""
import pytest
from pydantic import ValidationError

from auto_coding_agent.models.task import Task, Module, Subtask, TaskStatus
from auto_coding_agent.models.design_doc import DesignDoc
from auto_coding_agent.models.api_spec import APISpec, APIParameter
from auto_coding_agent.models.db_model import DBModel, DBField


class TestSubtask:
    """测试 Subtask 模型"""

    def test_create_subtask(self):
        """测试创建子任务"""
        subtask = Subtask(
            id="subtask-001",
            name="用户登录",
            description="实现用户登录功能",
            api_path="/api/v1/auth/login",
            api_method="POST",
        )
        assert subtask.id == "subtask-001"
        assert subtask.name == "用户登录"
        assert subtask.api_path == "/api/v1/auth/login"
        assert subtask.api_method == "POST"
        assert subtask.status == "pending"

    def test_subtask_with_dependencies(self):
        """测试带依赖的子任务"""
        subtask = Subtask(
            id="subtask-002",
            name="获取用户信息",
            description="获取用户信息",
            dependencies=["subtask-001"],  # 依赖登录
        )
        assert "subtask-001" in subtask.dependencies


class TestModule:
    """测试 Module 模型"""

    def test_create_module(self):
        """测试创建模块"""
        module = Module(
            id="module-auth",
            name="认证模块",
            description="处理用户认证相关功能",
            goals=["实现用户注册", "实现用户登录", "实现Token管理"],
        )
        assert module.id == "module-auth"
        assert len(module.goals) == 3
        assert module.status == "pending"

    def test_module_with_subtasks(self):
        """测试带子任务的模块"""
        subtask = Subtask(id="subtask-001", name="登录", description="用户登录")
        module = Module(
            id="module-auth",
            name="认证模块",
            description="认证模块",
            subtasks=[subtask],
        )
        assert len(module.subtasks) == 1


class TestTask:
    """测试 Task 模型"""

    def test_create_task(self):
        """测试创建任务"""
        task = Task(
            id="task-001",
            name="用户认证系统",
            description="完整的用户认证系统",
            requirements="需要实现注册、登录、Token管理功能",
        )
        assert task.id == "task-001"
        assert task.status == TaskStatus.PENDING

    def test_task_with_modules(self):
        """测试带模块的任务"""
        module = Module(
            id="module-auth",
            name="认证模块",
            description="认证模块",
        )
        task = Task(
            id="task-001",
            name="用户认证系统",
            description="完整的用户认证系统",
            requirements="需要实现注册、登录、Token管理功能",
            modules=[module],
        )
        assert len(task.modules) == 1


class TestAPISpec:
    """测试 APISpec 模型"""

    def test_create_api_spec(self):
        """测试创建 API 规范"""
        api = APISpec(
            id="api-login",
            name="用户登录",
            path="/api/v1/auth/login",
            method="POST",
            description="用户登录接口",
        )
        assert api.method == "POST"
        assert api.path == "/api/v1/auth/login"


class TestDBModel:
    """测试 DBModel 模型"""

    def test_create_db_model(self):
        """测试创建数据库模型"""
        db_model = DBModel(
            id="db-user",
            name="users",
            description="用户表",
            fields=[
                DBField(
                    name="id",
                    type="INTEGER",
                    description="用户ID",
                    primary_key=True,
                    auto_increment=True,
                ),
                DBField(
                    name="username",
                    type="VARCHAR(100)",
                    description="用户名",
                    required=True,
                    unique=True,
                    max_length=100,
                ),
            ],
        )
        assert db_model.name == "users"
        assert len(db_model.fields) == 2
        assert db_model.fields[0].primary_key is True
