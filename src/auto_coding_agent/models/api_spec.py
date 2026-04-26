"""API 接口规范模型"""
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict


class APIParameter(BaseModel):
    """API 参数定义"""
    name: str = Field(..., description="参数名称")
    type: str = Field(..., description="参数类型")
    required: bool = Field(default=True, description="是否必填")
    description: str = Field(..., description="参数描述")
    default: Optional[Any] = Field(None, description="默认值")


class APISpec(BaseModel):
    """API 接口规范"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "api-001",
                "name": "用户登录",
                "path": "/api/v1/auth/login",
                "method": "POST",
                "description": "用户登录接口",
                "request_params": [
                    {
                        "name": "username",
                        "type": "string",
                        "required": True,
                        "description": "用户名"
                    },
                    {
                        "name": "password",
                        "type": "string",
                        "required": True,
                        "description": "密码"
                    }
                ],
                "request_body": {
                    "type": "object",
                    "properties": {
                        "username": {"type": "string"},
                        "password": {"type": "string"}
                    }
                },
                "response_format": {
                    "type": "object",
                    "properties": {
                        "token": {"type": "string"},
                        "user_id": {"type": "string"}
                    }
                },
                "subtask_id": "subtask-login",
                "module_id": "module-auth"
            }
        }
    )

    id: str = Field(..., description="API 唯一标识")
    name: str = Field(..., description="API 名称")
    path: str = Field(..., description="API 路径")
    method: str = Field(..., description="HTTP 方法: GET/POST/PUT/DELETE/PATCH")
    description: str = Field(..., description="API 描述")
    request_params: list[APIParameter] = Field(default_factory=list, description="请求参数")
    request_body: Optional[dict] = Field(None, description="请求体格式")
    response_format: Optional[dict] = Field(None, description="响应数据格式")
    response_example: Optional[str] = Field(None, description="响应示例")
    subtask_id: Optional[str] = Field(None, description="关联的子任务 ID")
    module_id: Optional[str] = Field(None, description="关联的模块 ID")
