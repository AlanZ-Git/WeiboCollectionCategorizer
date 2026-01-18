# 微博数据原始格式和API接口

> 从 weibo-crawler 项目提取的微博数据格式参考

## 一、微博API接口

### 1.1 获取用户微博列表

```python
# 用户微博列表API
url = "https://m.weibo.cn/api/container/getIndex"

params = {
    "containerid": "230413" + str(user_id),  # 230413 是用户微博的容器ID前缀
    "page": page,                              # 页码，从1开始
    "count": page_weibo_count,                 # 每页微博数，通常为10
}

# 带关键词搜索
params = {
    "container_ext": "profile_uid:" + str(user_id),
    "containerid": "100103type=401&q=" + query,
    "page_type": "searchall",
    "page": page,
    "count": page_weibo_count,
}
```

**响应结构**：
```json
{
  "data": {
    "cards": [
      {
        "card_group": [
          {
            "mblog": {
              // 单条微博的完整数据结构，见下方
            }
          }
        ]
      }
    ]
  }
}
```

### 1.2 获取单条微博详情

```python
# 单条微博API
url = "https://m.weibo.cn/detail/{weibo_id}"

# 示例
url = "https://m.weibo.cn/detail/1234567890"
```

**响应解析**：
```python
# 响应是一个包含JavaScript的HTML页面
# 需要提取其中的 "status" 对象
html = response.text
html = html[html.find('"status":'):]
html = html[:html.rfind('"call"')]
html = html[:html.rfind(",")]
html = "{" + html + "}"
js = json.loads(html, strict=False)
weibo_info = js.get("status")  # 这就是单条微博的完整数据
```

### 1.3 获取评论

```python
# 热门评论API
url = "https://m.weibo.cn/comments/hotflow?max_id_type=0"

params = {
    "id": weibo_id,
    "mid": weibo_id,
    "max_id": max_id,
    "max_id_type": 0,
}

# 普通评论API
url = "https://m.weibo.cn/api/comments/show?id={weibo_id}&page={page}"
```

### 1.4 获取转发

```python
# 转发列表API
url = "https://m.weibo.cn/api/statuses/repostTimeline"

params = {
    "id": weibo_id,
    "page": page,
    "count": count,
}
```

## 二、微博数据结构

### 2.1 完整的微博原始数据示例

```json
{
  "mblog": {
    "id": "1234567890",
    "bid": "Iabc123xyz",                  // 微博的字符串ID
    "created_at": "Mon Jan 15 10:30:00 +0800 2024",
    "source": "iPhone 15 Pro Max",
    "text": "<a href=\"...\">...</a>微博正文内容<a href=\"...\">...</a>",
    "textLength": 123,
    "pic_num": 9,                        // 图片数量

    "user": {
      "id": 1669879400,
      "screen_name": "用户昵称",
      "profile_image_url": "...",
      "profile_url": "...",
      "gender": "m",                     // m=男, f=女, n=未知
      "birthday": "1900-01-01",
      "location": "北京",
      "ip_location": "发布于 北京",
      "education": "大学",
      "company": "公司名称",
      "sunshine": "320",
      "registration_time": "2010-01-01",
      "statuses_count": 12345,            // 微博数
      "followers_count": 67890,           // 粉丝数
      "follow_count": 123,                // 关注数
      "verified": true,
      "verified_reason": "知名博主",
      "description": "个人简介"
    },

    "pics": [                            // 图片列表
      {
        "pid": "abc123",
        "url": "...",                    // 小图
        "large": {
          "url": "https://..."            // 大图URL
        },
        "original": {
          "url": "https://..."            // 原图URL
        }
      }
    ],

    "page_info": {                       // 视频/文章信息
      "type": "video",
      "page_title": "视频标题",
      "media_info": {
        "mp4_720p_mp4": "https://...",   // 720p高清
        "mp4_hd_url": "https://...",     // 高清
        "mp4_sd_url": "https://...",     // 标清
        "mp4_ld_mp4": "https://...",     // 流畅
        "stream_url_hd": "https://...",  // HD流
        "stream_url": "https://..."      // 普通流
      },
      "urls": {
        "mp4_720p_mp4": "https://...",
        "mp4_hd_url": "https://..."
      }
    },

    "live_photo": [                      // Live Photo视频URL列表
      "https://wx1.sinaimg.cn/large/...",
      "https://wx2.sinaimg.cn/large/..."
    ],

    "retweeted_status": {                // 转发的原微博
      // 结构与mblog相同，递归结构
    },

    "attitudes_count": 1234,             // 点赞数
    "comments_count": 567,               // 评论数
    "reposts_count": 89,                 // 转发数

    "isLongText": true,                  // 是否为长微博
    "edit_count": 2,                     // 编辑次数
    "edit_at": "Mon Jan 15 11:00:00 +0800 2024",

    "topics": ["话题1", "话题2"],         // 参与的话题
    "at_users": ["用户A", "用户B"],       // @的用户

    "geo": {                             // 地理位置
      "coordinates": [116.404, 39.915],
      "detail": "北京 天安门"
    }
  }
}
```

### 2.2 解析后的标准数据结构

```python
weibo = OrderedDict({
    # 基本字段
    "user_id": 1669879400,
    "screen_name": "用户昵称",
    "id": 1234567890,                    # 微博数字ID
    "bid": "Iabc123xyz",                 # 微博字符串ID

    # 内容字段
    "text": "微博正文内容",               # 纯文本，可移除HTML
    "article_url": "http://t.cn/...",    # 头条文章URL

    # 多媒体字段
    "pics": "http://...,http://...",     # 图片URL，逗号分隔
    "video_url": "http://...",           # 视频URL
    "live_photo_url": "http://...;...",  # Live Photo URL，分号分隔

    # 元数据
    "location": "北京 天安门",            # 发布位置
    "created_at": "2024-01-15T10:30:00", # 标准化时间
    "full_created_at": "2024-01-15 10:30:00", # 完整时间
    "source": "iPhone 15 Pro Max",       # 发布工具

    # 统计数据
    "attitudes_count": 1234,             # 点赞数
    "comments_count": 567,               # 评论数
    "reposts_count": 89,                 # 转发数

    # 交互数据
    "topics": "话题1,话题2",              # 话题，逗号分隔
    "at_users": "用户A,用户B",           # @用户，逗号分隔

    # 编辑信息
    "edited": true,                      # 是否编辑过
    "edit_count": 2,                     # 编辑次数

    # 转发相关（如果是转发微博）
    "retweet": {                         # 转发的原微博
        # 结构与上面的微博相同
    }
})
```

## 三、关键字段说明

### 3.1 微博ID

- **id**: 数字ID，如 `1234567890`
- **bid**: 字符串ID，如 `Iabc123xyz`
- 两者可以通过URL相互关联：
  - `https://m.weibo.cn/detail/{id}`
  - `https://weibo.com/{user_id}/{bid}`

### 3.2 时间格式

**原始格式**：
```
Mon Jan 15 10:30:00 +0800 2024
刚刚
5分钟前
2小时前
昨天 10:30
```

**标准化格式**：
```python
DTFORMAT = "%Y-%m-%dT%H:%M:%S"
# 例如: "2024-01-15T10:30:00"

full_created_at = "%Y-%m-%d %H:%M:%S"
# 例如: "2024-01-15 10:30:00"
```

### 3.3 图片URL优先级

```python
# 优先级：large > url > original
pic_list = [
    pic['large']['url'] for pic in pic_info
    if isinstance(pic, dict) and pic.get('large')
]
pics = ",".join(pic_list)
```

### 3.4 视频URL优先级

```python
video_url = (
    media_info.get("mp4_720p_mp4") or    # 720p高清（最优先）
    media_info.get("mp4_hd_url") or      # 高清
    media_info.get("hevc_mp4_hd") or     # HEVC高清
    media_info.get("mp4_sd_url") or      # 标清
    media_info.get("mp4_ld_mp4") or      # 流畅
    media_info.get("stream_url_hd") or   # HD流
    media_info.get("stream_url")         # 普通流
)
```

### 3.5 Live Photo

- **live_photo**: 字符串列表，每个元素是一个视频URL
- **格式**: 用分号 `;` 分隔的字符串
- **示例**: `"http://url1.mp4;http://url2.mp4"`

### 3.6 长微博

- **isLongText**: 布尔值，标识是否为长微博
- **pic_num > 9**: 多图微博（超过9张图）也会被当作长微博
- **获取方式**: 需要单独调用 `https://m.weibo.cn/detail/{id}` 获取完整内容

## 四、HTTP请求配置

### 4.1 Headers

```python
headers = {
    'Referer': 'https://m.weibo.cn/',
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'cache-control': 'max-age=0',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
}
```

### 4.2 Cookie处理

**核心Cookie**：
```python
# 只需要 SUB 字段即可工作
cookies = {
    'SUB': '你的SUB值'
}
```

**完整Cookie**：
```python
cookies = {
    'SUB': '_2A25...',
    'XSRF-TOKEN': '...',
    '_T_WM': '...',
}
```

**Session预热**：
```python
# 先访问首页，让服务器下发指纹
session.get("https://m.weibo.cn", headers=headers)
```

### 4.3 请求频率控制

```python
# 每次请求添加随机延迟
sleep(random.uniform(1.0, 2.5))

# 每爬1-5页随机等待6-10秒
if page % random.randint(1, 5) == 0:
    sleep(random.uniform(6, 10))

# 重试机制：最多重试5次
max_retries = 5
backoff_factor = 5  # 指数退避
```

## 五、数据解析技巧

### 5.1 HTML标签处理

```python
from lxml import etree

# 移除HTML标签，提取纯文本
selector = etree.HTML(weibo_info["text"])
text_list = selector.xpath("//text()")

# 合并被分割的@用户和#话题
text_list_modified = []
for ele in range(len(text_list)):
    if ele > 0 and (text_list[ele-1].startswith(('@','#')) or
                    text_list[ele].startswith(('@','#'))):
        text_list_modified[-1] += text_list[ele]
    else:
        text_list_modified.append(text_list[ele])

text = "\n".join(text_list_modified)
```

### 5.2 话题提取

```python
span_list = selector.xpath("//span[@class='surl-text']")
topic_list = []
for span in span_list:
    text = span.xpath("string(.)")
    if len(text) > 2 and text[0] == "#" and text[-1] == "#":
        topic_list.append(text[1:-1])

topics = ",".join(topic_list)
```

### 5.3 @用户提取

```python
a_list = selector.xpath("//a")
at_list = []
for a in a_list:
    href = a.xpath("@href")[0]
    text = a.xpath("string(.)")
    if "@" + href[3:] == text:
        at_list.append(text[1:])

at_users = ",".join(at_list)
```

## 六、错误处理

### 6.1 验证码处理

```python
# API返回验证码URL时
if js.get("url"):
    # 打开浏览器让用户手动验证
    webbrowser.open(js["url"])
    input("完成验证码后，请输入 'y' 继续：")
```

### 6.2 请求失败重试

```python
max_retries = 5
for i in range(max_retries):
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except RequestException as e:
        if i < max_retries - 1:
            sleep(2 ** i)  # 指数退避
        else:
            logger.error(f"请求失败: {e}")
            return None
```

### 6.3 Cookie失效检测

```python
# 检查登录状态
if response.json().get("errno") == 20000:
    logger.error("Cookie已失效，请更新Cookie")
    sys.exit(1)
```

## 七、总结

**关键要点**：
1. ✅ API使用 `m.weibo.cn` 域名
2. ✅ 核心Cookie只需要 `SUB` 字段
3. ✅ 单条微博通过 `/detail/{id}` 获取
4. ✅ 图片URL用逗号分隔，Live Photo用分号分隔
5. ✅ 视频URL按清晰度优先级选择
6. ✅ 需要处理长微博和转发微博的递归结构
7. ✅ 请求频率控制在每秒1-2次，添加随机延迟

**兼容性**：
- 与你的项目（WeiboCollectionCategorizer）保持一致的接口格式
- 数据字段命名规范保持一致
- 可直接用于迁移和参考
