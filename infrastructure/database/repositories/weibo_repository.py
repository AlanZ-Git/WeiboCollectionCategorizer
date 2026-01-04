"""
微博数据访问层
"""
from typing import List, Optional, Dict
from datetime import datetime

from core.models.weibo import Weibo


class WeiboRepository:
    """微博数据访问层"""

    def __init__(self, db_connection):
        """
        初始化微博仓库

        Args:
            db_connection: DatabaseConnection实例
        """
        self.db = db_connection

    def add(self, weibo: Weibo) -> int:
        """
        添加微博

        Args:
            weibo: 微博实例

        Returns:
            int: 记录ID

        Raises:
            sqlite3.IntegrityError: source_url或weibo_id已存在
        """
        now = datetime.now()
        weibo.created_at = now
        weibo.updated_at = now

        data = weibo.to_dict()

        sql = """
        INSERT INTO weibos (
            user_id, weibo_id, bid, screen_name, text, article_url, topics,
            source_url, is_retweet, retweet_id, retweet_text, retweet_screen_name,
            retweet_user_id, retweet_source_url, publish_time, created_at, updated_at,
            raw_data, download_status, category, tags, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, (
                data['user_id'],
                data['weibo_id'],
                data['bid'],
                data['screen_name'],
                data['text'],
                data['article_url'],
                data['topics'],
                data['source_url'],
                data['is_retweet'],
                data['retweet_id'],
                data['retweet_text'],
                data['retweet_screen_name'],
                data['retweet_user_id'],
                data['retweet_source_url'],
                data.get('publish_time'),
                data['created_at'],
                data['updated_at'],
                data.get('raw_data'),
                data['download_status'],
                data.get('category'),
                data['tags'],
                data.get('notes')
            ))
            weibo.id = cursor.lastrowid
            return weibo.id

    def get_by_id(self, weibo_id: int) -> Optional[Weibo]:
        """
        根据ID获取微博

        Args:
            weibo_id: 数据库记录ID

        Returns:
            Optional[Weibo]: 微博实例,不存在则返回None
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM weibos WHERE id = ?", (weibo_id,))
            row = cursor.fetchone()
            if row:
                return Weibo.from_db_row(row)
            return None

    def get_by_weibo_id(self, weibo_id: int) -> Optional[Weibo]:
        """
        根据微博ID获取微博

        Args:
            weibo_id: 微博数字ID

        Returns:
            Optional[Weibo]: 微博实例,不存在则返回None
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM weibos WHERE weibo_id = ?", (weibo_id,))
            row = cursor.fetchone()
            if row:
                return Weibo.from_db_row(row)
            return None

    def get_by_bid(self, bid: str) -> Optional[Weibo]:
        """
        根据bid获取微博

        Args:
            bid: 微博字符串ID

        Returns:
            Optional[Weibo]: 微博实例,不存在则返回None
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM weibos WHERE bid = ?", (bid,))
            row = cursor.fetchone()
            if row:
                return Weibo.from_db_row(row)
            return None

    def get_by_source_url(self, source_url: str) -> Optional[Weibo]:
        """
        根据source_url获取微博 (用于去重)

        Args:
            source_url: 微博来源URL

        Returns:
            Optional[Weibo]: 微博实例,不存在则返回None
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM weibos WHERE source_url = ?", (source_url,))
            row = cursor.fetchone()
            if row:
                return Weibo.from_db_row(row)
            return None

    def exists(self, source_url: str) -> bool:
        """
        检查微博是否已存在

        Args:
            source_url: 微博来源URL

        Returns:
            bool: 是否存在
        """
        return self.get_by_source_url(source_url) is not None

    def update(self, weibo: Weibo):
        """
        更新微博记录

        Args:
            weibo: 微博实例
        """
        weibo.updated_at = datetime.now()
        data = weibo.to_dict()

        sql = """
        UPDATE weibos SET
            user_id = ?, bid = ?, screen_name = ?, text = ?, article_url = ?,
            topics = ?, is_retweet = ?, retweet_id = ?, retweet_text = ?,
            retweet_screen_name = ?, retweet_user_id = ?, retweet_source_url = ?,
            publish_time = ?, updated_at = ?, raw_data = ?, download_status = ?,
            category = ?, tags = ?, notes = ?
        WHERE id = ?
        """

        with self.db.get_connection() as conn:
            conn.execute(sql, (
                data['user_id'],
                data['bid'],
                data['screen_name'],
                data['text'],
                data['article_url'],
                data['topics'],
                data['is_retweet'],
                data['retweet_id'],
                data['retweet_text'],
                data['retweet_screen_name'],
                data['retweet_user_id'],
                data['retweet_source_url'],
                data.get('publish_time'),
                data['updated_at'],
                data.get('raw_data'),
                data['download_status'],
                data.get('category'),
                data['tags'],
                data.get('notes'),
                weibo.id
            ))

    def list(self, filters: Dict = None, limit: int = 100, offset: int = 0) -> List[Weibo]:
        """
        根据条件查询微博列表

        Args:
            filters: 过滤条件
            limit: 限制数量
            offset: 偏移量

        Returns:
            List[Weibo]: 微博列表
        """
        sql = "SELECT * FROM weibos WHERE 1=1"
        params = []

        if filters:
            if 'category' in filters:
                sql += " AND category = ?"
                params.append(filters['category'])
            if 'is_retweet' in filters:
                sql += " AND is_retweet = ?"
                params.append(1 if filters['is_retweet'] else 0)
            if 'user_id' in filters:
                sql += " AND user_id = ?"
                params.append(filters['user_id'])
            if 'download_status' in filters:
                sql += " AND download_status = ?"
                params.append(filters['download_status'])

        sql += " ORDER BY publish_time DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, params)
            rows = cursor.fetchall()
            return [Weibo.from_db_row(row) for row in rows]

    def search(self, keyword: str, limit: int = 100) -> List[Weibo]:
        """
        全文搜索微博

        Args:
            keyword: 搜索关键词
            limit: 限制数量

        Returns:
            List[Weibo]: 微博列表
        """
        sql = """
        SELECT * FROM weibos
        WHERE text LIKE ? OR screen_name LIKE ? OR topics LIKE ?
        ORDER BY publish_time DESC
        LIMIT ?
        """

        pattern = f"%{keyword}%"
        with self.db.get_connection() as conn:
            cursor = conn.execute(sql, (pattern, pattern, pattern, limit))
            rows = cursor.fetchall()
            return [Weibo.from_db_row(row) for row in rows]

    def get_categories(self) -> List[str]:
        """
        获取所有分类

        Returns:
            List[str]: 分类列表
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                "SELECT DISTINCT category FROM weibos WHERE category IS NOT NULL ORDER BY category"
            )
            rows = cursor.fetchall()
            return [row[0] for row in rows]

    def get_statistics(self) -> Dict:
        """
        获取微博统计信息

        Returns:
            Dict: 统计信息
        """
        stats = {}

        with self.db.get_connection() as conn:
            # 总数
            cursor = conn.execute("SELECT COUNT(*) FROM weibos")
            stats['total'] = cursor.fetchone()[0]

            # 原创/转发计数
            cursor = conn.execute("SELECT COUNT(*) FROM weibos WHERE is_retweet = 0")
            stats['original'] = cursor.fetchone()[0]
            cursor = conn.execute("SELECT COUNT(*) FROM weibos WHERE is_retweet = 1")
            stats['retweet'] = cursor.fetchone()[0]

            # 分类统计
            cursor = conn.execute("""
                SELECT category, COUNT(*) as count
                FROM weibos
                WHERE category IS NOT NULL
                GROUP BY category
                ORDER BY count DESC
            """)
            stats['by_category'] = dict(cursor.fetchall())

            # 下载状态统计
            cursor = conn.execute("""
                SELECT download_status, COUNT(*) as count
                FROM weibos
                GROUP BY download_status
            """)
            stats['by_download_status'] = dict(cursor.fetchall())

        return stats

    def delete(self, weibo_id: int):
        """
        删除微博

        Args:
            weibo_id: 数据库记录ID
        """
        with self.db.get_connection() as conn:
            conn.execute("DELETE FROM weibos WHERE id = ?", (weibo_id,))
