"""设计文档模型"""
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class DesignDoc(BaseModel):
    """设计文档：可落地为 md 文件"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "design-001",
                "title": "用户认证模块设计文档",
                "content": "# 用户认证模块设计\n\n## 1. 模块目标\n实现用户注册、登录、Token 管理功能。",
                "module_id": "module-auth",
                "task_id": "task-001",
                "author": "architect",
                "version": "1.0"
            }
        }
    )

    id: str = Field(..., description="文档唯一标识")
    title: str = Field(..., description="文档标题")
    content: str = Field(..., description="文档内容（Markdown 格式）")
    module_id: Optional[str] = Field(None, description="关联的模块 ID")
    task_id: Optional[str] = Field(None, description="关联的任务 ID")
    author: str = Field(default="architect", description="文档作者")
    version: str = Field(default="1.0", description="文档版本")
    created_at: Optional[str] = Field(None, description="创建时间")
    updated_at: Optional[str] = Field(None, description="更新时间")
