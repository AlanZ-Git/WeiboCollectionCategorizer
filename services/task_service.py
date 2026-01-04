"""
任务管理服务
"""
from typing import List, Optional, Dict
import time

from core.models.task import Task, TaskType, TaskStatus
from infrastructure.database.repositories.task_repository import TaskRepository


class TaskService:
    """任务管理服务"""

    def __init__(self, task_repository: TaskRepository):
        """
        初始化任务服务

        Args:
            task_repository: 任务仓库实例
        """
        self.task_repo = task_repository

    def add_task(self, url: str, task_type: TaskType = TaskType.SINGLE,
                 notes: str = None, metadata: Dict = None) -> Task:
        """
        添加新任务

        Args:
            url: 任务URL
            task_type: 任务类型
            notes: 任务备注
            metadata: 元数据

        Returns:
            Task: 创建的任务实例

        Raises:
            ValueError: URL已存在
        """
        # 检查URL是否已存在
        if self.task_repo.exists(url):
            raise ValueError(f"任务URL已存在: {url}")

        # 创建任务
        task = Task(
            url=url,
            task_type=task_type,
            notes=notes,
            metadata=metadata or {}
        )

        # 保存到数据库
        task_id = self.task_repo.add(task)
        task.id = task_id

        return task

    def get_task(self, task_id: int) -> Optional[Task]:
        """
        获取任务

        Args:
            task_id: 任务ID

        Returns:
            Optional[Task]: 任务实例
        """
        return self.task_repo.get_by_id(task_id)

    def get_pending_tasks(self, limit: int = None) -> List[Task]:
        """
        获取待处理任务

        Args:
            limit: 限制数量

        Returns:
            List[Task]: 任务列表
        """
        return self.task_repo.get_pending_tasks(limit)

    def get_all_tasks(self, status: TaskStatus = None, limit: int = None) -> List[Task]:
        """
        获取所有任务

        Args:
            status: 过滤状态
            limit: 限制数量

        Returns:
            List[Task]: 任务列表
        """
        return self.task_repo.get_all_tasks(status, limit)

    def update_task_status(self, task_id: int, status: TaskStatus,
                           error_message: str = None):
        """
        更新任务状态

        Args:
            task_id: 任务ID
            status: 新状态
            error_message: 错误信息
        """
        self.task_repo.update_status(task_id, status, error_message)

    def mark_task_processing(self, task_id: int):
        """
        标记任务为处理中

        Args:
            task_id: 任务ID
        """
        self.update_task_status(task_id, TaskStatus.PROCESSING)

    def mark_task_completed(self, task_id: int):
        """
        标记任务为完成

        Args:
            task_id: 任务ID
        """
        self.update_task_status(task_id, TaskStatus.COMPLETED)

    def mark_task_failed(self, task_id: int, error_message: str):
        """
        标记任务为失败

        Args:
            task_id: 任务ID
            error_message: 错误信息
        """
        self.task_repo.increment_retry(task_id)
        self.update_task_status(task_id, TaskStatus.FAILED, error_message)

    def retry_task(self, task_id: int) -> bool:
        """
        重试任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 是否可以重试
        """
        task = self.get_task(task_id)
        if not task:
            return False

        if not task.can_retry():
            return False

        # 重置状态为pending
        self.update_task_status(task_id, TaskStatus.PENDING)
        return True

    def delete_task(self, task_id: int):
        """
        删除任务

        Args:
            task_id: 任务ID
        """
        self.task_repo.delete(task_id)

    def get_statistics(self) -> Dict:
        """
        获取任务统计信息

        Returns:
            Dict: 统计信息
        """
        return self.task_repo.get_statistics()

    def process_pending_tasks(self, processor_func, batch_size: int = 10,
                              delay: float = 2.0) -> Dict:
        """
        批量处理待处理任务

        Args:
            processor_func: 处理函数,接收Task作为参数
            batch_size: 批次大小
            delay: 请求延迟(秒),模拟人类操作

        Returns:
            Dict: 处理结果统计
        """
        stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'errors': []
        }

        while True:
            # 获取一批待处理任务
            tasks = self.get_pending_tasks(limit=batch_size)
            if not tasks:
                break

            for task in tasks:
                stats['total'] += 1

                try:
                    # 标记为处理中
                    self.mark_task_processing(task.id)

                    # 添加延迟,模拟人类操作速度
                    if stats['total'] > 1:
                        time.sleep(delay)

                    # 调用处理函数
                    processor_func(task)

                    # 标记为完成
                    self.mark_task_completed(task.id)
                    stats['success'] += 1

                except Exception as e:
                    error_msg = str(e)
                    self.mark_task_failed(task.id, error_msg)
                    stats['failed'] += 1
                    stats['errors'].append({
                        'task_id': task.id,
                        'url': task.url,
                        'error': error_msg
                    })

        return stats
