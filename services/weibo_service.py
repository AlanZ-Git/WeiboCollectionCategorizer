"""
微博处理服务
"""
from typing import List, Optional, Dict
from datetime import datetime

from core.models.weibo import Weibo
from infrastructure.database.repositories.weibo_repository import WeiboRepository


class WeiboService:
    """微博业务服务"""

    def __init__(self, weibo_repository: WeiboRepository):
        """
        初始化微博服务

        Args:
            weibo_repository: 微博仓库实例
        """
        self.weibo_repo = weibo_repository

    def save_weibo(self, weibo: Weibo, update_if_exists: bool = False) -> int:
        """
        保存微博,自动去重 (基于source_url)

        Args:
            weibo: 微博实例
            update_if_exists: 如果存在是否更新

        Returns:
            int: 记录ID

        Raises:
            ValueError: 微博已存在且update_if_exists=False
        """
        # 检查是否已存在
        existing = self.weibo_repo.get_by_source_url(weibo.source_url)

        if existing:
            if update_if_exists:
                # 更新现有记录
                weibo.id = existing.id
                self.weibo_repo.update(weibo)
                return weibo.id
            else:
                raise ValueError(f"微博已存在: {weibo.source_url}")

        # 添加新记录
        weibo_id = self.weibo_repo.add(weibo)
        return weibo_id

    def get_weibo(self, weibo_id: int) -> Optional[Weibo]:
        """
        获取微博

        Args:
            weibo_id: 数据库记录ID

        Returns:
            Optional[Weibo]: 微博实例
        """
        return self.weibo_repo.get_by_id(weibo_id)

    def get_weibo_by_source_url(self, source_url: str) -> Optional[Weibo]:
        """
        根据source_url获取微博

        Args:
            source_url: 微博来源URL

        Returns:
            Optional[Weibo]: 微博实例
        """
        return self.weibo_repo.get_by_source_url(source_url)

    def search_weibos(self, keyword: str, limit: int = 100) -> List[Weibo]:
        """
        搜索微博

        Args:
            keyword: 搜索关键词
            limit: 限制数量

        Returns:
            List[Weibo]: 微博列表
        """
        return self.weibo_repo.search(keyword, limit)

    def get_weibos_by_category(self, category: str, limit: int = 100) -> List[Weibo]:
        """
        根据分类获取微博

        Args:
            category: 分类名称
            limit: 限制数量

        Returns:
            List[Weibo]: 微博列表
        """
        return self.weibo_repo.list(filters={'category': category}, limit=limit)

    def get_weibos_by_user(self, user_id: int, limit: int = 100) -> List[Weibo]:
        """
        根据用户ID获取微博

        Args:
            user_id: 用户ID
            limit: 限制数量

        Returns:
            List[Weibo]: 微博列表
        """
        return self.weibo_repo.list(filters={'user_id': user_id}, limit=limit)

    def list_weibos(self, filters: Dict = None, limit: int = 100,
                    offset: int = 0) -> List[Weibo]:
        """
        查询微博列表

        Args:
            filters: 过滤条件
            limit: 限制数量
            offset: 偏移量

        Returns:
            List[Weibo]: 微博列表
        """
        return self.weibo_repo.list(filters, limit, offset)

    def classify_weibo(self, weibo_id: int, category: str, tags: List[str] = None,
                       notes: str = None):
        """
        分类微博

        Args:
            weibo_id: 数据库记录ID
            category: 分类名称
            tags: 标签列表
            notes: 备注
        """
        weibo = self.weibo_repo.get_by_id(weibo_id)
        if not weibo:
            raise ValueError(f"微博不存在: {weibo_id}")

        weibo.category = category
        if tags:
            weibo.tags = tags
        if notes:
            weibo.notes = notes

        self.weibo_repo.update(weibo)

    def update_download_status(self, weibo_id: int, status: str):
        """
        更新下载状态

        Args:
            weibo_id: 数据库记录ID
            status: 下载状态 (pending/completed/failed)
        """
        weibo = self.weibo_repo.get_by_id(weibo_id)
        if not weibo:
            raise ValueError(f"微博不存在: {weibo_id}")

        weibo.download_status = status
        self.weibo_repo.update(weibo)

    def get_categories(self) -> List[str]:
        """
        获取所有分类

        Returns:
            List[str]: 分类列表
        """
        return self.weibo_repo.get_categories()

    def get_statistics(self) -> Dict:
        """
        获取微博统计信息

        Returns:
            Dict: 统计信息
        """
        return self.weibo_repo.get_statistics()

    def delete_weibo(self, weibo_id: int):
        """
        删除微博

        Args:
            weibo_id: 数据库记录ID
        """
        self.weibo_repo.delete(weibo_id)

    def export_to_csv(self, output_path: str, filters: Dict = None):
        """
        导出微博到CSV (待实现)

        Args:
            output_path: 输出文件路径
            filters: 过滤条件

        Note:
            此功能将在后续阶段实现
        """
        # TODO: 实现CSV导出功能
        raise NotImplementedError("CSV导出功能将在后续版本实现")
