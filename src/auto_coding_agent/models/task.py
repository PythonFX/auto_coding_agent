"""任务模型：总任务、模块、子任务的数据结构"""
from typing import Optional
from pydantic import BaseModel, Field


class Subtask(BaseModel):
    """子任务：最小开发单元"""
    id: str = Field(..., description="子任务唯一标识")
    name: str = Field(..., description="子任务名称")
    description: str = Field(..., description="子任务描述")
    api_path: Optional[str] = Field(None, description="API 路径")
    api_method: Optional[str] = Field(None, description="API 方法 GET/POST/PUT/DELETE")
    request_format: Optional[dict] = Field(None, description="请求数据格式")
    response_format: Optional[dict] = Field(None, description="响应数据格式")
    dependencies: list[str] = Field(default_factory=list, description="依赖的子任务ID列表")
    status: str = Field(default="pending", description="状态: pending/in_progress/completed/failed")
    assignee: Optional[str] = Field(None, description="分配的 programmer agent id")
    file_path: Optional[str] = Field(None, description="实现文件路径")
    test_file_path: Optional[str] = Field(None, description="测试文件路径")


class Module(BaseModel):
    """任务模块：包含多个子任务"""
    id: str = Field(..., description="模块唯一标识")
    name: str = Field(..., description="模块名称")
    description: str = Field(..., description="模块描述")
    goals: list[str] = Field(default_factory=list, description="模块实现目标")
    subtasks: list[Subtask] = Field(default_factory=list, description="子任务列表")
    dependencies: list[str] = Field(default_factory=list, description="依赖的模块ID列表")
    status: str = Field(default="pending", description="状态: pending/in_progress/completed/failed")
    assignee: Optional[str] = Field(None, description="分配的 programmer agent id")
    design_doc_path: Optional[str] = Field(None, description="设计文档路径")


class Task(BaseModel):
    """总任务：包含多个模块"""
    id: str = Field(..., description="任务唯一标识")
    name: str = Field(..., description="任务名称")
    description: str = Field(..., description="任务描述")
    requirements: str = Field(..., description="用户需求描述")
    modules: list[Module] = Field(default_factory=list, description="模块列表")
    status: str = Field(default="pending", description="状态: pending/planning/approved/developing/testing/completed/failed")
    created_at: Optional[str] = Field(None, description="创建时间")
    summary_doc_path: Optional[str] = Field(None, description="总结文档路径")
    readme_path: Optional[str] = Field(None, description="README 文档路径")


class TaskStatus:
    """任务状态常量"""
    PENDING = "pending"
    PLANNING = "planning"
    APPROVED = "approved"
    DEVELOPING = "developing"
    TESTING = "testing"
    COMPLETED = "completed"
    FAILED = "failed"


class ModuleStatus:
    """模块状态常量"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class SubtaskStatus:
    """子任务状态常量"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
