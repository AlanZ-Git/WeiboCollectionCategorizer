"""
媒体下载服务
"""
from typing import List, Optional
from pathlib import Path

from core.models.media_file import MediaFile, MediaType, DownloadStatus
from core.models.weibo import Weibo
from infrastructure.database.repositories.media_file_repository import MediaFileRepository
from infrastructure.storage.path_manager import PathManager


class MediaDownloaderService:
    """媒体下载服务"""

    def __init__(self, media_repository: MediaFileRepository, path_manager: PathManager):
        """
        初始化媒体下载服务

        Args:
            media_repository: 媒体文件仓库
            path_manager: 路径管理器
        """
        self.media_repo = media_repository
        self.path_manager = path_manager

    def add_media_file(self, weibo_id: int, media_type: MediaType,
                       original_url: str, width: int = None, height: int = None) -> MediaFile:
        """
        添加媒体文件记录

        Args:
            weibo_id: 微博ID
            media_type: 媒体类型
            original_url: 原始URL
            width: 图片宽度(可选)
            height: 图片高度(可选)

        Returns:
            MediaFile: 媒体文件实例
        """
        media_file = MediaFile(
            weibo_id=weibo_id,
            media_type=media_type,
            original_url=original_url,
            width=width,
            height=height
        )

        media_id = self.media_repo.add(media_file)
        media_file.id = media_id

        return media_file

    def add_media_files_from_urls(self, weibo_id: int, media_type: MediaType,
                                   urls: List[str]) -> List[MediaFile]:
        """
        批量添加媒体文件记录

        Args:
            weibo_id: 微博ID
            media_type: 媒体类型
            urls: URL列表

        Returns:
            List[MediaFile]: 媒体文件列表
        """
        media_files = []

        for url in urls:
            # 检查是否已存在
            if not self.media_repo.exists(weibo_id, url):
                media_file = self.add_media_file(weibo_id, media_type, url)
                media_files.append(media_file)

        return media_files

    def get_media_files(self, weibo_id: int, media_type: MediaType = None) -> List[MediaFile]:
        """
        获取微博的媒体文件

        Args:
            weibo_id: 微博ID
            media_type: 过滤媒体类型

        Returns:
            List[MediaFile]: 媒体文件列表
        """
        return self.media_repo.get_by_weibo_id(weibo_id, media_type)

    def get_pending_downloads(self, media_type: MediaType = None,
                              limit: int = None) -> List[MediaFile]:
        """
        获取待下载的媒体文件

        Args:
            media_type: 过滤媒体类型
            limit: 限制数量

        Returns:
            List[MediaFile]: 媒体文件列表
        """
        return self.media_repo.get_pending_downloads(media_type, limit)

    def mark_download_completed(self, media_id: int, local_path: str):
        """
        标记下载完成

        Args:
            media_id: 记录ID
            local_path: 本地路径
        """
        self.media_repo.update_status(media_id, DownloadStatus.COMPLETED, local_path)

    def mark_download_failed(self, media_id: int):
        """
        标记下载失败

        Args:
            media_id: 记录ID
        """
        self.media_repo.update_status(media_id, DownloadStatus.FAILED)

    def get_local_media_path(self, weibo_id: int, bid: str,
                              media_type: MediaType, index: int) -> Path:
        """
        生成媒体文件本地路径

        Args:
            weibo_id: 微博数字ID
            bid: 微博字符串ID
            media_type: 媒体类型
            index: 序号

        Returns:
            Path: 本地文件路径
        """
        # 确定文件扩展名
        extensions = {
            MediaType.IMAGE: '.jpg',
            MediaType.VIDEO: '.mp4',
            MediaType.LIVEPHOTO: '.mov'
        }

        ext = extensions.get(media_type, '.bin')
        filename = f"{weibo_id}_{bid}_{index}{ext}"

        return self.path_manager.get_media_path(filename)

    def check_file_exists(self, file_path: Path) -> bool:
        """
        检查文件是否已存在

        Args:
            file_path: 文件路径

        Returns:
            bool: 是否存在
        """
        return self.path_manager.exists(file_path)

    def prepare_weibo_media(self, weibo: Weibo) -> dict:
        """
        准备微博的媒体文件信息

        Args:
            weibo: 微博实例

        Returns:
            dict: 媒体信息字典
            {
                'images': List[MediaFile],
                'videos': List[MediaFile],
                'total': int
            }
        """
        media_info = {
            'images': [],
            'videos': [],
            'total': 0
        }

        if not weibo.id:
            # 微博尚未保存到数据库,无法关联媒体文件
            return media_info

        # 获取所有媒体文件
        all_media = self.get_media_files(weibo.id)

        for media in all_media:
            if media.media_type == MediaType.IMAGE:
                media_info['images'].append(media)
            elif media.media_type in [MediaType.VIDEO, MediaType.LIVEPHOTO]:
                media_info['videos'].append(media)

        media_info['total'] = len(all_media)

        return media_info

    def delete_weibo_media(self, weibo_id: int):
        """
        删除微博的所有媒体文件记录

        Args:
            weibo_id: 微博ID

        Note:
            此操作仅删除数据库记录,不会删除实际文件
        """
        self.media_repo.delete_by_weibo_id(weibo_id)

    def get_statistics(self) -> dict:
        """
        获取媒体文件统计信息

        Returns:
            dict: 统计信息
        """
        stats = {
            'total': 0,
            'by_type': {},
            'by_status': {}
        }

        # TODO: 实现统计功能
        # 需要在MediaFileRepository中添加统计方法

        return stats
