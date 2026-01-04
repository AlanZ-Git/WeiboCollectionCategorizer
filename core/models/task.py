"""
任务数据模型
"""
import sqlite3
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict
from datetime import datetime
from enum import Enum


class TaskType(Enum):
    """任务类型"""
    SINGLE = 'single'
    FAVORITES = 'favorites'


class TaskStatus(Enum):
    """任务状态"""
    PENDING = 'pending'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'


@dataclass
class Task:
    """任务模型"""
    url: str
    task_type: TaskType = TaskType.SINGLE
    status: TaskStatus = TaskStatus.PENDING
    priority: int = 0
    retry_count: int = 0
    max_retries: int = 3
    error_message: Optional[str] = None
    notes: Optional[str] = None
    metadata: Dict = field(default_factory=dict)

    # 数据库字段
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def can_retry(self) -> bool:
        """
        是否可以重试

        Returns:
            bool: 是否可以重试
        """
        return self.retry_count < self.max_retries

    def increment_retry(self):
        """增加重试计数"""
        self.retry_count += 1
        self.updated_at = datetime.now()

    def to_dict(self) -> Dict:
        """
        转换为字典

        Returns:
            Dict: 字典表示
        """
        data = asdict(self)
        # 转换枚举类型
        if isinstance(data['task_type'], TaskType):
            data['task_type'] = data['task_type'].value
        if isinstance(data['status'], TaskStatus):
            data['status'] = data['status'].value
        # 转换datetime
        for key in ['created_at', 'updated_at', 'started_at', 'completed_at']:
            if data[key] and isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        """
        从字典创建实例

        Args:
            data: 字典数据

        Returns:
            Task: 任务实例
        """
        # 转换枚举类型
        if 'task_type' in data and isinstance(data['task_type'], str):
            data['task_type'] = TaskType(data['task_type'])
        if 'status' in data and isinstance(data['status'], str):
            data['status'] = TaskStatus(data['status'])

        # 转换datetime
        for key in ['created_at', 'updated_at', 'started_at', 'completed_at']:
            if data.get(key) and isinstance(data[key], str):
                data[key] = datetime.fromisoformat(data[key])

        # 处理metadata
        if 'metadata' in data and isinstance(data['metadata'], str):
            import json
            data['metadata'] = json.loads(data['metadata'])

        return cls(**data)

    @classmethod
    def from_db_row(cls, row: sqlite3.Row) -> 'Task':
        """
        从数据库行创建实例

        Args:
            row: sqlite3.Row对象

        Returns:
            Task: 任务实例
        """
        data = dict(row)
        return cls.from_dict(data)
