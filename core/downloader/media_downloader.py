"""
媒体文件下载器
"""
import time
import requests
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass

from core.models.media_file import MediaFile, MediaType, DownloadStatus
from infrastructure.storage.path_manager import PathManager


@dataclass
class DownloadConfig:
    """下载配置"""
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 2.0
    chunk_size: int = 8192
    overwrite: bool = False
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    # 微博防盗链需要Cookie和Referer
    cookie: str = ""
    referer: str = "https://weibo.com"


class MediaDownloader:
    """媒体文件下载器"""

    def __init__(self, path_manager: PathManager, config: DownloadConfig = None):
        """
        初始化下载器

        Args:
            path_manager: 路径管理器
            config: 下载配置
        """
        self.path_manager = path_manager
        self.config = config or DownloadConfig()
        self.session = requests.Session()
        self._setup_session()

    def _setup_session(self):
        """设置会话"""
        self.session.headers.update({
            "User-Agent": self.config.user_agent,
            "Referer": self.config.referer,
        })
        # 如果提供了Cookie,则添加到请求头
        if self.config.cookie:
            self.session.headers.update({
                "Cookie": self.config.cookie,
            })

    def _add_delay(self):
        """添加请求延迟,模拟人类操作"""
        time.sleep(self.config.retry_delay)

    def download_file(self, url: str, save_path: Path) -> bool:
        """
        下载单个文件

        Args:
            url: 文件URL
            save_path: 保存路径

        Returns:
            bool: 是否成功
        """
        # 检查文件是否已存在
        if not self.config.overwrite and self.path_manager.exists(save_path):
            return True

        for attempt in range(self.config.max_retries):
            try:
                self._add_delay()

                response = self.session.get(
                    url,
                    stream=True,
                    timeout=self.config.timeout
                )
                response.raise_for_status()

                # 确保目录存在
                save_path.parent.mkdir(parents=True, exist_ok=True)

                # 写入文件
                with open(save_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=self.config.chunk_size):
                        if chunk:
                            f.write(chunk)

                return True

            except Exception as e:
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                    continue
                else:
                    raise Exception(f"下载失败(已重试{self.config.max_retries}次): {e}")

        return False

    def download_image(self, url: str, user_id: int, bid: str,
                       index: int) -> Optional[str]:
        """
        下载图片

        Args:
            url: 图片URL
            user_id: 用户ID
            bid: 微博ID
            index: 序号

        Returns:
            Optional[str]: 本地路径,失败返回None
        """
        filename = f"{user_id}_{bid}_{index}.jpg"
        save_path = self.path_manager.get_media_path(
            filename=filename,
            media_type="images",
            user_id=user_id,
            bid=bid
        )

        try:
            success = self.download_file(url, save_path)
            if success:
                return str(save_path)
        except Exception as e:
            print(f"下载图片失败: {url}, 错误: {e}")

        return None

    def download_video(self, url: str, user_id: int, bid: str,
                       index: int) -> Optional[str]:
        """
        下载视频

        Args:
            url: 视频URL
            user_id: 用户ID
            bid: 微博ID
            index: 序号

        Returns:
            Optional[str]: 本地路径,失败返回None
        """
        filename = f"{user_id}_{bid}_{index}.mp4"
        save_path = self.path_manager.get_media_path(
            filename=filename,
            media_type="videos",
            user_id=user_id,
            bid=bid
        )

        try:
            success = self.download_file(url, save_path)
            if success:
                return str(save_path)
        except Exception as e:
            print(f"下载视频失败: {url}, 错误: {e}")

        return None

    def download_livephoto(self, url: str, user_id: int, bid: str,
                          index: int) -> Optional[str]:
        """
        下载LivePhoto视频

        Args:
            url: 视频URL
            user_id: 用户ID
            bid: 微博ID
            index: 序号

        Returns:
            Optional[str]: 本地路径,失败返回None
        """
        filename = f"{user_id}_{bid}_{index}.mov"
        save_path = self.path_manager.get_media_path(
            filename=filename,
            media_type="livephotos",
            user_id=user_id,
            bid=bid
        )

        try:
            success = self.download_file(url, save_path)
            if success:
                return str(save_path)
        except Exception as e:
            print(f"下载LivePhoto失败: {url}, 错误: {e}")

        return None

    def download_livephoto_image(self, url: str, user_id: int, bid: str,
                                index: int) -> Optional[str]:
        """
        下载LivePhoto图片

        Args:
            url: 图片URL
            user_id: 用户ID
            bid: 微博ID
            index: 序号

        Returns:
            Optional[str]: 本地路径,失败返回None
        """
        filename = f"{user_id}_{bid}_{index}.jpg"
        save_path = self.path_manager.get_media_path(
            filename=filename,
            media_type="livephotos",
            user_id=user_id,
            bid=bid
        )

        try:
            success = self.download_file(url, save_path)
            if success:
                return str(save_path)
        except Exception as e:
            print(f"下载LivePhoto图片失败: {url}, 错误: {e}")

        return None

    def download_media_list(self, urls: List[str], media_type: MediaType,
                            user_id: int, bid: str) -> List[str]:
        """
        批量下载媒体文件

        Args:
            urls: URL列表
            media_type: 媒体类型
            user_id: 用户ID
            bid: 微博ID

        Returns:
            List[str]: 成功下载的文件路径列表
        """
        downloaded_paths = []

        for i, url in enumerate(urls, start=1):
            if media_type == MediaType.IMAGE:
                path = self.download_image(url, user_id, bid, i)
            elif media_type == MediaType.VIDEO:
                path = self.download_video(url, user_id, bid, i)
            elif media_type == MediaType.LIVEPHOTO:
                path = self.download_livephoto(url, user_id, bid, i)
            else:
                continue

            if path:
                downloaded_paths.append(path)

        return downloaded_paths

    def close(self):
        """关闭会话"""
        self.session.close()
