"""
任务数据访问层
"""
from typing import List, Optional, Dict
from datetime import datetime

from core.models.task import Task, TaskType, TaskStatus


class TaskRepository:
    """任务数据访问层"""

    def __init__(self, db_connection):
        """
        初始化任务仓库

        Args:
            db_connection: DatabaseConnection实例
        """
        self.db = db_connection

    def add(self, task: Task) -> int:
        """
        添加任务

        Args:
            task: 任务实例

        Returns:
            int: 任务ID

        Raises:
            sqlite3.IntegrityError: URL已存在
        """
        now = datetime.now()
        task.created_at = now
        task.updated_at = now

        data = task.to_dict()

        sql = """
        INSERT INTO tasks (
            url, task_type, status, priority, retry_count, max_retries,
            error_message, notes, metadata, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, (
                data['url'],
                data['task_type'],
                data['status'],
                data['priority'],
                data['retry_count'],
                data['max_retries'],
                data['error_message'],
                data['notes'],
                str(data['metadata']),  # 转换为JSON字符串
                data['created_at'],
                data['updated_at']
            ))
            task.id = cursor.lastrowid
            return task.id

    def get_by_id(self, task_id: int) -> Optional[Task]:
        """
        根据ID获取任务

        Args:
            task_id: 任务ID

        Returns:
            Optional[Task]: 任务实例,不存在则返回None
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            if row:
                return Task.from_db_row(row)
            return None

    def get_by_url(self, url: str) -> Optional[Task]:
        """
        根据URL获取任务

        Args:
            url: 任务URL

        Returns:
            Optional[Task]: 任务实例,不存在则返回None
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM tasks WHERE url = ?", (url,))
            row = cursor.fetchone()
            if row:
                return Task.from_db_row(row)
            return None

    def get_pending_tasks(self, limit: int = None) -> List[Task]:
        """
        获取待处理任务

        Args:
            limit: 限制数量,默认不限制

        Returns:
            List[Task]: 任务列表
        """
        sql = "SELECT * FROM tasks WHERE status = ? ORDER BY priority DESC, created_at ASC"
        if limit:
            sql += f" LIMIT {limit}"

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, (TaskStatus.PENDING.value,))
            rows = cursor.fetchall()
            return [Task.from_db_row(row) for row in rows]

    def get_all_tasks(self, status: TaskStatus = None, limit: int = None) -> List[Task]:
        """
        获取所有任务

        Args:
            status: 过滤状态
            limit: 限制数量

        Returns:
            List[Task]: 任务列表
        """
        sql = "SELECT * FROM tasks"
        params = []

        if status:
            sql += " WHERE status = ?"
            params.append(status.value)

        sql += " ORDER BY created_at DESC"

        if limit:
            sql += f" LIMIT {limit}"

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            return [Task.from_db_row(row) for row in rows]

    def update_status(self, task_id: int, status: TaskStatus,
                      error_message: str = None):
        """
        更新任务状态

        Args:
            task_id: 任务ID
            status: 新状态
            error_message: 错误信息
        """
        sql = """
        UPDATE tasks
        SET status = ?, error_message = ?, updated_at = ?
        WHERE id = ?
        """

        now = datetime.now()
        with self.db.get_connection() as conn:
            conn.execute(sql, (status.value, error_message, now.isoformat(), task_id))

            # 更新时间戳
            if status == TaskStatus.PROCESSING:
                conn.execute("UPDATE tasks SET started_at = ? WHERE id = ?",
                           (now.isoformat(), task_id))
            elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                conn.execute("UPDATE tasks SET completed_at = ? WHERE id = ?",
                           (now.isoformat(), task_id))

    def increment_retry(self, task_id: int):
        """
        增加重试计数

        Args:
            task_id: 任务ID
        """
        sql = """
        UPDATE tasks
        SET retry_count = retry_count + 1, updated_at = ?
        WHERE id = ?
        """

        with self.db.get_connection() as conn:
            conn.execute(sql, (datetime.now().isoformat(), task_id))

    def exists(self, url: str) -> bool:
        """
        检查URL是否已存在

        Args:
            url: 任务URL

        Returns:
            bool: 是否存在
        """
        return self.get_by_url(url) is not None

    def delete(self, task_id: int):
        """
        删除任务

        Args:
            task_id: 任务ID
        """
        with self.db.get_connection() as conn:
            conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    def get_statistics(self) -> Dict:
        """
        获取任务统计信息

        Returns:
            Dict: 统计信息
        """
        stats = {}

        with self.db.get_connection() as conn:
            # 总数
            cursor = conn.execute("SELECT COUNT(*) FROM tasks")
            stats['total'] = cursor.fetchone()[0]

            # 各状态计数
            for status in TaskStatus:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM tasks WHERE status = ?",
                    (status.value,)
                )
                stats[status.name] = cursor.fetchone()[0]

            # 各类型计数
            for task_type in TaskType:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM tasks WHERE task_type = ?",
                    (task_type.value,)
                )
                stats[task_type.name] = cursor.fetchone()[0]

        return stats
