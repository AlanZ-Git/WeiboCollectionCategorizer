"""
媒体文件数据模型
"""
import sqlite3
from dataclasses import dataclass, asdict
from typing import Optional
from datetime import datetime
from enum import Enum


class MediaType(Enum):
    """媒体类型"""
    IMAGE = 'image'
    VIDEO = 'video'
    LIVEPHOTO = 'livephoto'


class DownloadStatus(Enum):
    """下载状态"""
    PENDING = 'pending'
    COMPLETED = 'completed'
    FAILED = 'failed'


@dataclass
class MediaFile:
    """媒体文件模型"""
    weibo_id: int
    media_type: MediaType
    original_url: str

    # 可选字段
    local_path: Optional[str] = None
    file_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[int] = None  # 视频时长(秒)
    download_status: DownloadStatus = DownloadStatus.PENDING

    # 数据库字段
    id: Optional[int] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """
        转换为字典

        Returns:
            dict: 字典表示
        """
        data = asdict(self)
        # 转换枚举类型
        if isinstance(data['media_type'], MediaType):
            data['media_type'] = data['media_type'].value
        if isinstance(data['download_status'], DownloadStatus):
            data['download_status'] = data['download_status'].value
        # 转换datetime
        if data.get('created_at') and isinstance(data['created_at'], datetime):
            data['created_at'] = data['created_at'].isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'MediaFile':
        """
        从字典创建实例

        Args:
            data: 字典数据

        Returns:
            MediaFile: 媒体文件实例
        """
        # 转换枚举类型
        if 'media_type' in data and isinstance(data['media_type'], str):
            data['media_type'] = MediaType(data['media_type'])
        if 'download_status' in data and isinstance(data['download_status'], str):
            data['download_status'] = DownloadStatus(data['download_status'])

        # 转换datetime
        if data.get('created_at') and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])

        return cls(**data)

    @classmethod
    def from_db_row(cls, row: sqlite3.Row) -> 'MediaFile':
        """
        从数据库行创建实例

        Args:
            row: sqlite3.Row对象

        Returns:
            MediaFile: 媒体文件实例
        """
        data = dict(row)
        return cls.from_dict(data)
