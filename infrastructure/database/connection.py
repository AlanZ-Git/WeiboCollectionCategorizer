"""
数据库连接管理器
"""
import sqlite3
from contextlib import contextmanager
from typing import Generator
from pathlib import Path


class DatabaseConnection:
    """数据库连接管理器"""

    def __init__(self, db_path: str | Path):
        """
        初始化数据库连接管理器

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """
        获取数据库连接 (上下文管理器)

        Yields:
            sqlite3.Connection: 数据库连接

        Example:
            >>> db = DatabaseConnection('data/weibo.db')
            >>> with db.get_connection() as conn:
            ...     cursor = conn.execute("SELECT * FROM tasks")
            ...     results = cursor.fetchall()
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 返回字典格式
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise
        finally:
            conn.close()

    def execute_script(self, script: str):
        """
        执行SQL脚本

        Args:
            script: SQL脚本内容
        """
        with self.get_connection() as conn:
            conn.executescript(script)

    def execute(self, sql: str, params: tuple = None):
        """
        执行单条SQL语句

        Args:
            sql: SQL语句
            params: 参数元组

        Returns:
            cursor: 执行结果游标
        """
        with self.get_connection() as conn:
            cursor = conn.execute(sql, params or ())
            return cursor

    def executemany(self, sql: str, params_list: list):
        """
        批量执行SQL语句

        Args:
            sql: SQL语句
            params_list: 参数列表

        Returns:
            cursor: 执行结果游标
        """
        with self.get_connection() as conn:
            cursor = conn.executemany(sql, params_list)
            return cursor

    def table_exists(self, table_name: str) -> bool:
        """
        检查表是否存在

        Args:
            table_name: 表名

        Returns:
            bool: 表是否存在
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                (table_name,)
            )
            return cursor.fetchone() is not None

    def get_table_info(self, table_name: str) -> list:
        """
        获取表结构信息

        Args:
            table_name: 表名

        Returns:
            list: 表结构信息列表
        """
        with self.get_connection() as conn:
            cursor = conn.execute(f"PRAGMA table_info({table_name})")
            return cursor.fetchall()
