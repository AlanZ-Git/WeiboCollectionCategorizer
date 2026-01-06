"""
微博API客户端
"""
import re
import json
import time
import requests
from typing import Optional, Dict, List
from dataclasses import dataclass


@dataclass
class APIConfig:
    """API配置"""
    timeout: int = 10
    max_retries: int = 3
    retry_delay: float = 2.0
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


class WeiboAPIClient:
    """微博API客户端"""

    def __init__(self, cookie: str, config: APIConfig = None):
        """
        初始化API客户端

        Args:
            cookie: 微博Cookie
            config: API配置
        """
        self.cookie = cookie
        self.config = config or APIConfig()
        self.session = requests.Session()
        self._setup_headers()

    def _setup_headers(self):
        """设置请求头"""
        self.session.headers.update({
            "User-Agent": self.config.user_agent,
            "Cookie": self.cookie,
            "X-Requested-With": "XMLHttpRequest",
        })

    def _add_delay(self):
        """添加请求延迟,模拟人类操作"""
        time.sleep(self.config.retry_delay)

    def extract_ids_from_url(self, url: str) -> tuple[Optional[str], Optional[str]]:
        """
        从URL中提取用户ID和微博ID

        Args:
            url: 微博URL

        Returns:
            tuple: (user_id, weibo_id) 失败返回 (None, None)
        """
        pattern = r'weibo\.com/(\d+)/(\w+)'
        match = re.search(pattern, url)
        if match:
            return match.group(1), match.group(2)
        return None, None

    def fetch_single_weibo(self, user_id: str, weibo_id: str) -> Optional[Dict]:
        """
        获取单条微博的原始数据

        Args:
            user_id: 用户ID
            weibo_id: 微博ID (bid)

        Returns:
            Optional[Dict]: 微博原始数据,失败返回None
        """
        url = f"https://m.weibo.cn/detail/{weibo_id}"

        # 设置Referer
        headers = {"Referer": f"https://m.weibo.cn/detail/{weibo_id}"}

        for attempt in range(self.config.max_retries):
            try:
                self._add_delay()

                response = self.session.get(
                    url,
                    headers=headers,
                    timeout=self.config.timeout
                )
                response.raise_for_status()

                # 从HTML中提取渲染数据
                render_data = self._extract_render_data(response.text)
                if render_data and 'status' in render_data:
                    return render_data['status']

                # 如果没有找到,尝试其他提取方式
                return self._extract_fallback_data(response.text)

            except requests.RequestException as e:
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                    continue
                else:
                    raise Exception(f"获取微博失败(已重试{self.config.max_retries}次): {e}")
            except Exception as e:
                raise Exception(f"解析微博数据失败: {e}")

        return None

    def _extract_render_data(self, html: str) -> Optional[Dict]:
        """
        从HTML中提取渲染数据

        Args:
            html: HTML文本

        Returns:
            Optional[Dict]: 渲染数据
        """
        pattern = r'var \$render_data = \[(.*?)\]\[0\] \|\| \{\};'
        match = re.search(pattern, html, re.DOTALL)

        if match:
            json_str = match.group(1)
            try:
                return json.loads(json_str)
            except json.JSONDecodeError:
                return None

        return None

    def _extract_fallback_data(self, html: str) -> Optional[Dict]:
        """
        备用数据提取方法

        Args:
            html: HTML文本

        Returns:
            Optional[Dict]: 微博数据
        """
        # 尝试查找其他可能的数据格式
        # 这里可以根据实际情况添加更多提取方式
        return None

    def fetch_favorites(self, page: int = 1, count: int = 20) -> List[Dict]:
        """
        获取收藏列表

        Args:
            page: 页码
            count: 每页数量

        Returns:
            List[Dict]: 收藏列表
        """
        url = "https://weibo.com/ajax/favorites/all_fav"
        params = {
            'page': page,
            'count': count
        }

        try:
            self._add_delay()

            response = self.session.get(
                url,
                params=params,
                timeout=self.config.timeout
            )
            response.raise_for_status()

            data = response.json()

            if data.get('ok') == 1:
                return data.get('data', [])

            return []

        except Exception as e:
            raise Exception(f"获取收藏失败: {e}")

    def check_cookie_valid(self) -> bool:
        """
        检查Cookie是否有效

        通过尝试获取一个公开的微博来验证Cookie

        Returns:
            bool: Cookie是否有效
        """
        try:
            # 尝试访问一个公开的微博API来验证Cookie
            # 使用一个知名用户的公开微博
            url = "https://m.weibo.cn/api/container/getIndex"
            params = {
                'type': 'uid',
                'value': '1044980795',  # 一个公开用户ID
                'containerid': '1076031044980795'
            }

            response = self.session.get(url, params=params, timeout=5)

            # 检查响应状态码和内容
            if response.status_code != 200:
                return False

            data = response.json()

            # 如果返回的ok字段为1,说明Cookie有效
            # 如果返回的ok字段为0或包含error相关字段,说明Cookie可能无效
            if data.get('ok') == 1:
                return True

            # 检查是否是登录相关的错误
            if 'errno' in data:
                # 微博常见错误码:
                # 20000: 未登录或Cookie失效
                # 20001: 需要登录
                # 20003: Cookie过期
                errno = data.get('errno')
                if errno in [20000, 20001, 20003]:
                    return False

            return False

        except Exception:
            return False

    def close(self):
        """关闭会话"""
        self.session.close()
