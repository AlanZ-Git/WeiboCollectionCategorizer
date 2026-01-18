# 获取用户收藏微博的方法

> **注意**: 本文档内容不属于 weibo-crawler 项目，而是基于 WeiboCollectionCategorizer 项目实现
>
> weibo-crawler 本身没有实现收藏功能，本文档是基于微博API标准格式和项目实际需求编写的实现指南。

## 一、收藏微博API接口

### 1.1 收藏列表API

```python
# 获取用户收藏列表
url = "https://weibo.com/ajax/favorites/all_fav"

params = {
    "page": page,     # 页码,从1开始
    "count": 20,      # 每页数量
}

headers = {
    "Cookie": "your_cookie_here",  # 需要登录用户的Cookie
    "User-Agent": "Mozilla/5.0 ...",
    "Referer": "https://weibo.com",
}
```

**响应结构**:
```json
{
  "ok": 1,              // 1=成功, 0=失败
  "data": [             // 直接是微博对象数组
    {
      "id": "1234567890",
      "bid": "Iabc123xyz",
      "created_at": "Mon Jan 15 10:30:00 +0800 2024",
      "text": "微博正文...",
      "user": { ... },
      "pics": [ ... ],
      "page_info": { ... },
      // ... 完整微博数据结构
    },
    // ... 更多微博
  ]
}
```

**重要说明**:
- API地址: `https://weibo.com/ajax/favorites/all_fav`
- 必须提供登录用户的Cookie
- `ok=1` 表示成功, `ok=0` 或包含errno表示失败
- 数据直接在 `data` 数组中,无需从cards/card_group/mblog提取

### 1.2 错误响应

```json
// Cookie失效或未登录
{
  "ok": 0,
  "errno": 20000,      // 20000/20001/20003表示登录相关错误
  "msg": "错误信息"
}
```

**常见错误码**:
- `20000`: 未登录或Cookie失效
- `20001`: 需要登录
- `20003`: Cookie过期

## 二、实现方法

### 2.1 核心获取函数

```python
import requests
import time
from dataclasses import dataclass
from typing import List, Dict, Optional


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

    def fetch_favorites(self, page: int = 1, count: int = 20) -> List[Dict]:
        """
        获取收藏列表

        Args:
            page: 页码
            count: 每页数量

        Returns:
            List[Dict]: 收藏列表(微博原始数据数组)

        Raises:
            Exception: 获取失败时抛出异常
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

            # 检查错误码
            if 'errno' in data:
                errno = data.get('errno')
                if errno in [20000, 20001, 20003]:
                    raise Exception(f"Cookie已失效或未登录 (errno={errno})")

            return []

        except requests.RequestException as e:
            raise Exception(f"网络请求失败: {e}")
        except Exception as e:
            raise Exception(f"获取收藏失败: {e}")
```

### 2.2 检查Cookie有效性

```python
    def check_cookie_valid(self) -> bool:
        """
        检查Cookie是否有效

        Returns:
            bool: Cookie是否有效
        """
        try:
            # 尝试访问一个公开的API来验证Cookie
            url = "https://m.weibo.cn/api/container/getIndex"
            params = {
                'type': 'uid',
                'value': '1044980795',  # 一个公开用户ID
                'containerid': '1076031044980795'
            }

            response = self.session.get(url, params=params, timeout=5)

            if response.status_code != 200:
                return False

            data = response.json()

            # 如果返回的ok字段为1,说明Cookie有效
            if data.get('ok') == 1:
                return True

            # 检查是否是登录相关的错误
            if 'errno' in data:
                errno = data.get('errno')
                if errno in [20000, 20001, 20003]:
                    return False

            return False

        except Exception:
            return False
```

### 2.3 关闭客户端

```python
    def close(self):
        """关闭客户端"""
        if self.session:
            self.session.close()
```

## 三、数据解析

收藏API返回的微博数据结构与标准微博格式完全一致。

**数据结构详细说明**请参考:
- [01_weibo_data_format.md](01_weibo_data_format.md) - 微博数据原始格式和API接口

**解析实现**请使用项目提供的类:
- `WeiboParser` - 位于 `core/parser/weibo_parser.py`
- 支持解析微博正文、转发信息、话题标签等

**示例**:
```python
from core.parser.weibo_parser import WeiboParser

parser = WeiboParser()

# 解析单条微博
weibo = parser.parse(raw_data)
# weibo = {
#     'user_id': 1234567890,
#     'weibo_id': 1234567890,
#     'bid': 'Iabc123xyz',
#     'screen_name': '用户昵称',
#     'text': '微博正文...',
#     'source_url': 'https://weibo.com/1234567890/Iabc123xyz',
#     'is_retweet': False,
#     'raw_data': {...}
# }
```

## 四、媒体文件处理

### 4.1 提取媒体URL

**媒体下载详细说明**请参考:
- [03_media_download.md](03_media_download.md) - 多媒体下载接口和格式规范

**提取媒体URL**请使用 `WeiboParser.extract_media_urls()`:

```python
from core.parser.weibo_parser import WeiboParser

parser = WeiboParser()

# 提取媒体URL
media_urls = parser.extract_media_urls(raw_data)
# media_urls = {
#     'images': ['https://...', 'https://...'],      # 普通图片
#     'videos': ['https://...'],                     # 视频
#     'livephotos': ['https://...', 'https://...']   # LivePhoto视频
# }
```

**注意**: 对于转发微博，会自动优先提取原微博的媒体文件。

### 4.2 下载媒体文件

**下载实现**请使用项目提供的 `MediaDownloader` 类:
- 位于 `core/downloader/media_downloader.py`
- 支持图片/视频/LivePhoto下载
- 自动处理重试、延迟、文件类型检测等

```python
from core.downloader.media_downloader import MediaDownloader, DownloadConfig

# 初始化下载器
config = DownloadConfig(cookie=cookie)
downloader = MediaDownloader(download_dir, config)

# 下载图片
downloader.download_image(url, user_id, bid, index)

# 下载视频
downloader.download_video(url, user_id, bid, index)

# 下载LivePhoto
downloader.download_livephoto(url, user_id, bid, index)
```

## 五、完整获取流程

### 5.1 获取所有收藏

```python
from typing import List, Dict


def get_all_favorites(api_client: WeiboAPIClient, parser: WeiboParser,
                     max_pages: int = None) -> List[Dict]:
    """
    获取所有收藏微博

    Args:
        api_client: API客户端实例
        parser: 解析器实例
        max_pages: 最大页数,None表示全部

    Returns:
        List[Dict]: 解析后的微博列表
    """
    all_weibos = []
    page = 1

    while True:
        print(f"正在获取第 {page} 页收藏...")

        try:
            # 获取当前页
            raw_data_list = api_client.fetch_favorites(page=page, count=20)

            if not raw_data_list:
                print("没有更多收藏了")
                break

            # 解析当前页
            for raw_data in raw_data_list:
                try:
                    weibo = parser.parse(raw_data)
                    if weibo:
                        all_weibos.append(weibo)
                except Exception as e:
                    print(f"解析微博失败: {e}")
                    continue

            print(f"第 {page} 页获取到 {len(raw_data_list)} 条收藏")

            # 检查是否达到最大页数
            if max_pages and page >= max_pages:
                print(f"已达到最大页数 {max_pages}")
                break

            # 如果返回数量少于20,说明已经是最后一页
            if len(raw_data_list) < 20:
                print("已获取所有收藏")
                break

            page += 1

        except Exception as e:
            print(f"获取第 {page} 页失败: {e}")
            break

    print(f"共获取到 {len(all_weibos)} 条收藏")
    return all_weibos
```

### 5.2 使用示例

```python
def main():
    """主程序: 获取并保存所有收藏"""

    # 1. 初始化客户端
    cookie = "your_cookie_here"
    config = APIConfig()

    api_client = WeiboAPIClient(cookie, config)
    parser = WeiboParser()

    # 2. 检查Cookie
    if not api_client.check_cookie_valid():
        print("❌ Cookie已失效,请重新获取")
        return

    print("✅ Cookie有效,开始获取收藏...")

    # 3. 获取所有收藏
    weibos = get_all_favorites(api_client, parser, max_pages=None)

    if not weibos:
        print("❌ 未获取到任何收藏")
        return

    print(f"✅ 共获取到 {len(weibos)} 条收藏")

    # 4. 处理数据(保存到数据库或文件)
    for weibo in weibos:
        # 你的保存逻辑
        print(f"- {weibo['screen_name']}: {weibo['text'][:50]}...")
        save_weibo(weibo)  # 自定义的保存函数

    # 5. 关闭客户端
    api_client.close()

    print("✅ 完成!")


if __name__ == "__main__":
    main()
```

## 六、注意事项

### 6.1 API限制

- ⚠️ 必须使用登录用户的Cookie
- ⚠️ 请求频率过高可能被限流(建议每2-4秒一次请求)
- ⚠️ 部分微博可能已被原作者删除
- ⚠️ Cookie会定期失效,需要重新获取

### 6.2 反爬虫策略

```python
# 每次请求延迟2秒,模仿人类操作
time.sleep(2.0)

# 使用Session保持连接
session = requests.Session()

# 设置合理的请求头
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Cookie": cookie,
    "Referer": "https://weibo.com",
}
```

### 6.3 Cookie获取方式

1. 访问 https://weibo.com 并登录
2. 按F12打开开发者工具
3. 切换到Network标签
4. 刷新页面,找到任意请求
5. 在Headers中找到Cookie并复制

### 6.4 数据完整性

- 收藏中的微博可能已被原作者删除
- 转发微博的原微博可能已删除
- 需要处理这些异常情况
- 建议在解析时添加异常处理

## 七、完整示例

### 7.1 完整流程示例

```python
from pathlib import Path


def complete_example():
    """完整示例: 获取收藏 -> 解析 -> 下载媒体"""

    # 配置
    cookie = "your_cookie_here"
    download_dir = Path("./downloads")

    # 初始化
    config = APIConfig(retry_delay=2.0)
    api_client = WeiboAPIClient(cookie, config)
    parser = WeiboParser()

    try:
        # 1. 检查Cookie
        if not api_client.check_cookie_valid():
            print("❌ Cookie已失效")
            return

        # 2. 获取收藏
        print("开始获取收藏...")
        weibos = get_all_favorites(api_client, parser, max_pages=5)

        if not weibos:
            print("未获取到收藏")
            return

        print(f"获取到 {len(weibos)} 条收藏")

        # 3. 保存数据
        for weibo in weibos:
            print(f"\n{weibo['screen_name']}:")
            print(f"  {weibo['text'][:100]}...")
            print(f"  来源: {weibo['source_url']}")

            # 保存到数据库或文件
            # save_weibo(weibo)

        # 4. (可选) 下载媒体文件
        # print("\n开始下载媒体文件...")
        # download_favorites_media(weibos, download_dir, parser, cookie)

        print("\n✅ 全部完成!")

    finally:
        # 关闭客户端
        api_client.close()


if __name__ == "__main__":
    complete_example()
```

## 八、与WeiboCollectionCategorizer项目的关系

### 8.1 项目架构

```
WeiboCollectionCategorizer/
├── core/
│   ├── crawler/
│   │   └── weibo_api.py        # WeiboAPIClient实现
│   ├── parser/
│   │   └── weibo_parser.py     # WeiboParser实现
│   └── downloader/
│       └── media_downloader.py # MediaDownloader实现
├── services/
│   ├── weibo_service.py        # 微博业务服务
│   └── media_downloader_service.py  # 媒体下载服务
└── infrastructure/
    ├── storage/
    │   └── path_manager.py     # 路径管理
    └── database/
        └── repositories/       # 数据访问层
```

### 8.2 核心类对应关系

| 本文档类 | 项目实现 | 文件路径 |
|---------|---------|---------|
| `WeiboAPIClient` | `WeiboAPIClient` | `core/crawler/weibo_api.py` |
| `WeiboParser` | `WeiboParser` | `core/parser/weibo_parser.py` |
| `MediaDownloader` | `MediaDownloader` | `core/downloader/media_downloader.py` |
| `APIConfig` | `APIConfig` | `core/crawler/weibo_api.py` |
| `DownloadConfig` | `DownloadConfig` | `core/downloader/media_downloader.py` |

### 8.3 使用项目服务

```python
# 使用项目服务层的示例
from core.crawler.weibo_api import WeiboAPIClient, APIConfig
from core.parser.weibo_parser import WeiboParser
from core.downloader.media_downloader import MediaDownloader, DownloadConfig
from infrastructure.storage.path_manager import PathManager

# 初始化
api_client = WeiboAPIClient(cookie="your_cookie")
parser = WeiboParser()

# 获取收藏
raw_data_list = api_client.fetch_favorites(page=1, count=20)

# 解析
for raw_data in raw_data_list:
    weibo = parser.parse(raw_data)
    media_urls = parser.extract_media_urls(raw_data)
    # ...
```

## 九、总结

**关键要点**:
1. ✅ API: `https://weibo.com/ajax/favorites/all_fav` (注意不是m.weibo.cn)
2. ✅ 参数: `page`, `count` (简单参数)
3. ✅ 响应: `data` 数组直接包含微博对象
4. ✅ Cookie验证: 检查 `ok==1` 和 `errno` 字段
5. ✅ 重试机制: 最多3次重试
6. ✅ 延迟控制: 每次2秒延迟
7. ✅ 数据解析: 使用 `WeiboParser` 解析原始数据（详见[01_weibo_data_format.md](01_weibo_data_format.md)）
8. ✅ 媒体处理: 使用 `MediaDownloader` 下载媒体（详见[03_media_download.md](03_media_download.md)）

**实现建议**:
- 直接使用项目提供的 `WeiboAPIClient`, `WeiboParser`, `MediaDownloader`
- 遵守请求频率限制(2-4秒/次)
- 定期检查Cookie有效性
- 妥善处理异常情况

**相关文档**:
- [01_weibo_data_format.md](01_weibo_data_format.md) - 微博数据结构和API接口
- [02_download_weibo_by_url.md](02_download_weibo_by_url.md) - 根据URL下载单条微博
- [03_media_download.md](03_media_download.md) - 多媒体下载接口和格式规范
