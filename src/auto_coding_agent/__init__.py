"""Auto Coding Agent - 多 Agent 协作的自动编码系统"""
from .models import Task, Module, Subtask, DesignDoc, APISpec, DBModel
from .agents import Agent, Message
from .orchestrator import Orchestrator
from .architect import ArchitectAgent
from .architect_reviewer import ArchitectReviewerAgent
from .programmer import ProgrammerAgent
from .tester import TesterAgent
from .utils import LLM_Client, FileWriter, BashRunner

__version__ = "0.1.0"

__all__ = [
    # 模型
    "Task",
    "Module",
    "Subtask",
    "DesignDoc",
    "APISpec",
    "DBModel",
    # Agent
    "Agent",
    "Message",
    "Orchestrator",
    "ArchitectAgent",
    "ArchitectReviewerAgent",
    "ProgrammerAgent",
    "TesterAgent",
    # 工具
    "LLM_Client",
    "FileWriter",
    "BashRunner",
]
