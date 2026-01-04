"""
媒体文件数据访问层
"""
from typing import List, Optional
from datetime import datetime

from core.models.media_file import MediaFile, MediaType, DownloadStatus


class MediaFileRepository:
    """媒体文件数据访问层"""

    def __init__(self, db_connection):
        """
        初始化媒体文件仓库

        Args:
            db_connection: DatabaseConnection实例
        """
        self.db = db_connection

    def add(self, media_file: MediaFile) -> int:
        """
        添加媒体文件

        Args:
            media_file: 媒体文件实例

        Returns:
            int: 记录ID
        """
        if not media_file.created_at:
            media_file.created_at = datetime.now()

        data = media_file.to_dict()

        sql = """
        INSERT INTO media_files (
            weibo_id, media_type, original_url, local_path, file_size,
            width, height, duration, download_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, (
                data['weibo_id'],
                data['media_type'],
                data['original_url'],
                data['local_path'],
                data['file_size'],
                data['width'],
                data['height'],
                data['duration'],
                data['download_status'],
                data['created_at']
            ))
            media_file.id = cursor.lastrowid
            return media_file.id

    def get_by_id(self, media_id: int) -> Optional[MediaFile]:
        """
        根据ID获取媒体文件

        Args:
            media_id: 记录ID

        Returns:
            Optional[MediaFile]: 媒体文件实例
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM media_files WHERE id = ?", (media_id,))
            row = cursor.fetchone()
            if row:
                return MediaFile.from_db_row(row)
            return None

    def get_by_weibo_id(self, weibo_id: int, media_type: MediaType = None) -> List[MediaFile]:
        """
        根据微博ID获取媒体文件

        Args:
            weibo_id: 微博ID
            media_type: 过滤媒体类型

        Returns:
            List[MediaFile]: 媒体文件列表
        """
        sql = "SELECT * FROM media_files WHERE weibo_id = ?"
        params = [weibo_id]

        if media_type:
            sql += " AND media_type = ?"
            params.append(media_type.value)

        sql += " ORDER BY id ASC"

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            return [MediaFile.from_db_row(row) for row in rows]

    def update_status(self, media_id: int, status: DownloadStatus, local_path: str = None):
        """
        更新媒体文件下载状态

        Args:
            media_id: 记录ID
            status: 下载状态
            local_path: 本地路径
        """
        sql = "UPDATE media_files SET download_status = ?"
        params = [status.value]

        if local_path:
            sql += ", local_path = ?"
            params.append(local_path)

        sql += " WHERE id = ?"
        params.append(media_id)

        with self.db.get_connection() as conn:
            conn.execute(sql, params)

    def get_pending_downloads(self, media_type: MediaType = None, limit: int = None) -> List[MediaFile]:
        """
        获取待下载的媒体文件

        Args:
            media_type: 过滤媒体类型
            limit: 限制数量

        Returns:
            List[MediaFile]: 媒体文件列表
        """
        sql = "SELECT * FROM media_files WHERE download_status = ?"
        params = [DownloadStatus.PENDING.value]

        if media_type:
            sql += " AND media_type = ?"
            params.append(media_type.value)

        sql += " ORDER BY created_at ASC"

        if limit:
            sql += f" LIMIT {limit}"

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            return [MediaFile.from_db_row(row) for row in rows]

    def exists(self, weibo_id: int, original_url: str) -> bool:
        """
        检查媒体文件是否已存在

        Args:
            weibo_id: 微博ID
            original_url: 原始URL

        Returns:
            bool: 是否存在
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                "SELECT id FROM media_files WHERE weibo_id = ? AND original_url = ?",
                (weibo_id, original_url)
            )
            return cursor.fetchone() is not None

    def delete_by_weibo_id(self, weibo_id: int):
        """
        删除微博的所有媒体文件

        Args:
            weibo_id: 微博ID
        """
        with self.db.get_connection() as conn:
            conn.execute("DELETE FROM media_files WHERE weibo_id = ?", (weibo_id,))
