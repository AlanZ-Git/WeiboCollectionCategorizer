"""
微博数据模型
"""
import sqlite3
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict
from datetime import datetime


@dataclass
class Weibo:
    """微博数据模型"""
    user_id: int
    weibo_id: int
    bid: str
    screen_name: str
    text: str
    source_url: str
    is_retweet: bool = False

    # 可选字段
    article_url: Optional[str] = None
    topics: List[str] = field(default_factory=list)

    # 转发相关
    retweet_id: Optional[str] = None
    retweet_text: Optional[str] = None
    retweet_screen_name: Optional[str] = None
    retweet_user_id: Optional[int] = None
    retweet_source_url: Optional[str] = None

    # 时间
    publish_time: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # 元数据
    raw_data: Optional[Dict] = None
    download_status: str = 'pending'

    # 分类
    category: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    notes: Optional[str] = None

    # 数据库字段
    id: Optional[int] = None

    def to_dict(self) -> Dict:
        """
        转换为字典

        Returns:
            Dict: 字典表示
        """
        data = asdict(self)
        # 转换列表为逗号分隔字符串
        if data['topics']:
            data['topics'] = ','.join(data['topics'])
        else:
            data['topics'] = ''
        if data['tags']:
            import json
            data['tags'] = json.dumps(data['tags'], ensure_ascii=False)
        else:
            data['tags'] = ''
        # 转换datetime
        for key in ['publish_time', 'created_at', 'updated_at']:
            if data.get(key) and isinstance(data[key], datetime):
                data[key] = data[key].isoformat()
        # 转换raw_data
        if data.get('raw_data'):
            import json
            data['raw_data'] = json.dumps(data['raw_data'], ensure_ascii=False)
        # 转换布尔值
        data['is_retweet'] = 1 if data['is_retweet'] else 0
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> 'Weibo':
        """
        从字典创建实例

        Args:
            data: 字典数据

        Returns:
            Weibo: 微博实例
        """
        # 转换topics
        if 'topics' in data and isinstance(data['topics'], str):
            data['topics'] = [t for t in data['topics'].split(',') if t]

        # 转换tags
        if 'tags' in data and isinstance(data['tags'], str):
            import json
            try:
                data['tags'] = json.loads(data['tags'])
            except json.JSONDecodeError:
                data['tags'] = []

        # 转换datetime
        for key in ['publish_time', 'created_at', 'updated_at']:
            if data.get(key) and isinstance(data[key], str):
                data[key] = datetime.fromisoformat(data[key])

        # 转换raw_data
        if 'raw_data' in data and isinstance(data['raw_data'], str):
            import json
            try:
                data['raw_data'] = json.loads(data['raw_data'])
            except json.JSONDecodeError:
                data['raw_data'] = None

        # 转换布尔值
        if 'is_retweet' in data:
            if isinstance(data['is_retweet'], str):
                data['is_retweet'] = data['is_retweet'] == '1'
            else:
                data['is_retweet'] = bool(data['is_retweet'])

        return cls(**data)

    @classmethod
    def from_db_row(cls, row: sqlite3.Row) -> 'Weibo':
        """
        从数据库行创建实例

        Args:
            row: sqlite3.Row对象

        Returns:
            Weibo: 微博实例
        """
        data = dict(row)
        return cls.from_dict(data)
