"""
路径管理器 - 统一管理所有文件路径
"""
import os
from pathlib import Path
from typing import Dict
import json


class PathManager:
    """统一路径管理器"""

    def __init__(self, base_path: str = None):
        """
        初始化路径管理器

        Args:
            base_path: 基础路径,默认从配置文件读取
        """
        if base_path is None:
            base_path = self._load_download_path()

        self.base_dir = Path(base_path)
        self._ensure_directories()

    def _load_download_path(self) -> str:
        """从配置文件加载下载路径"""
        config_path = Path(__file__).parent.parent.parent / 'config' / 'setting.json'

        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get('download_path', 'download')
            except (json.JSONDecodeError, KeyError):
                pass

        return 'download'

    def _ensure_directories(self):
        """确保所有目录存在"""
        dirs = [
            self.base_dir,
            self.get_weibo_dir(),
            self.get_media_dir(),
            self.get_log_dir(),
            self.get_cache_dir(),
        ]
        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)

    def get_base_dir(self) -> Path:
        """获取基础目录"""
        return self.base_dir

    def get_weibo_dir(self) -> Path:
        """获取微博CSV目录"""
        return self.base_dir / 'weibo'

    def get_media_dir(self) -> Path:
        """获取媒体文件目录"""
        return self.base_dir / 'media'

    def get_log_dir(self) -> Path:
        """获取日志目录"""
        return self.base_dir / 'logs'

    def get_cache_dir(self) -> Path:
        """获取缓存目录"""
        return self.base_dir / 'cache'

    def get_db_path(self) -> Path:
        """获取数据库文件路径"""
        return self.base_dir / 'weibo.db'

    def get_config_path(self) -> Path:
        """获取配置文件路径"""
        return Path(__file__).parent.parent.parent / 'config' / 'setting.json'

    def get_media_path(self, filename: str, media_type: str = None,
                       user_id: int = None, bid: str = None) -> Path:
        """
        获取媒体文件完整路径

        Args:
            filename: 文件名
            media_type: 媒体类型(images/videos/livephotos)，可选
            user_id: 用户ID，可选
            bid: 微博ID，可选

        Returns:
            Path: 媒体文件完整路径

        Note:
            如果提供了media_type、user_id和bid，会按照以下结构组织:
            media/<media_type>/<user_id>/<bid>/filename
            否则直接放在 media/ 目录下
        """
        if media_type and user_id is not None and bid:
            # 按照类型和微博组织目录结构
            type_dir = self.get_media_dir() / media_type / str(user_id) / bid
            type_dir.mkdir(parents=True, exist_ok=True)
            return type_dir / filename
        else:
            # 直接放在media目录
            return self.get_media_dir() / filename

    def exists(self, path: Path) -> bool:
        """
        检查路径是否存在

        Args:
            path: 文件或目录路径

        Returns:
            bool: 是否存在
        """
        return path.exists()

    def get_all_paths(self) -> Dict[str, Path]:
        """
        获取所有主要路径

        Returns:
            Dict[str, Path]: 路径字典
        """
        return {
            'base': self.get_base_dir(),
            'weibo': self.get_weibo_dir(),
            'media': self.get_media_dir(),
            'logs': self.get_log_dir(),
            'cache': self.get_cache_dir(),
            'db': self.get_db_path(),
        }
