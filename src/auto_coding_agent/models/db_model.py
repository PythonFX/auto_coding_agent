"""Database Model 规范"""
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict


class DBField(BaseModel):
    """数据库字段定义"""
    name: str = Field(..., description="字段名称")
    type: str = Field(..., description="字段类型")
    description: str = Field(..., description="字段描述")
    required: bool = Field(default=True, description="是否必填")
    primary_key: bool = Field(default=False, description="是否为主键")
    auto_increment: bool = Field(default=False, description="是否自增")
    default: Optional[Any] = Field(None, description="默认值")
    max_length: Optional[int] = Field(None, description="最大长度")
    unique: bool = Field(default=False, description="是否唯一")
    index: bool = Field(default=False, description="是否建立索引")


class DBModel(BaseModel):
    """数据库模型定义"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "db-user",
                "name": "users",
                "description": "用户表",
                "fields": [
                    {
                        "name": "id",
                        "type": "INTEGER",
                        "description": "用户ID",
                        "required": True,
                        "primary_key": True,
                        "auto_increment": True
                    },
                    {
                        "name": "username",
                        "type": "VARCHAR(100)",
                        "description": "用户名",
                        "required": True,
                        "unique": True,
                        "max_length": 100
                    },
                    {
                        "name": "password_hash",
                        "type": "VARCHAR(255)",
                        "description": "密码哈希",
                        "required": True,
                        "max_length": 255
                    },
                    {
                        "name": "email",
                        "type": "VARCHAR(255)",
                        "description": "邮箱",
                        "required": False,
                        "unique": True,
                        "max_length": 255
                    },
                    {
                        "name": "created_at",
                        "type": "TIMESTAMP",
                        "description": "创建时间",
                        "required": True,
                        "default": "CURRENT_TIMESTAMP"
                    }
                ],
                "module_id": "module-auth"
            }
        }
    )

    id: str = Field(..., description="模型唯一标识")
    name: str = Field(..., description="模型名称（表名）")
    description: str = Field(..., description="模型描述")
    fields: list[DBField] = Field(default_factory=list, description="字段列表")
    module_id: Optional[str] = Field(None, description="关联的模块 ID")
    subtask_id: Optional[str] = Field(None, description="关联的子任务 ID")
