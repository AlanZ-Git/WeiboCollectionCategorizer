# 根据URL下载微博的方法

> 从 weibo-crawler 项目提取的单条微博下载逻辑

## 一、URL格式和ID提取

### 1.1 支持的URL格式

```python
# 格式1: m.weibo.cn 详情页
https://m.weibo.cn/detail/1234567890

# 格式2: weibo.com 完整URL
https://weibo.com/1669879400/Iabc123xyz
https://weibo.com/1669879400/Iabc123xyz?type=comment

# 格式3: weibo.cn 短URL
https://weibo.cn/1669879400/Iabc123xyz

# 格式4: 带参数的URL
https://weibo.com/1669879400/Iabc123xyz?from=page_1005051669879400_profile&wvr=6&mod=weibotime
```

### 1.2 ID提取方法

```python
import re

def extract_ids_from_url(url):
    """从URL中提取user_id和微博bid或id"""

    # 提取微博ID（数字ID或字符串ID）
    # m.weibo.cn/detail/1234567890
    match_detail = re.search(r'm\.weibo\.cn/detail/(\d+)', url)
    if match_detail:
        weibo_id = match_detail.group(1)
        return None, weibo_id  # 无user_id，有weibo_id

    # weibo.com/1669879400/Iabc123xyz
    match_weibo = re.search(r'weibo\.com[\/cn]?\/(\d+)\/([a-zA-Z0-9]+)', url)
    if match_weibo:
        user_id = match_weibo.group(1)
        bid = match_weibo.group(2)
        return user_id, bid

    # 如果只找到user_id
    match_user = re.search(r'weibo\.com[\/cn]?\/(\d+)', url)
    if match_user:
        user_id = match_user.group(1)
        return user_id, None

    return None, None
```

**使用示例**：
```python
url = "https://weibo.com/1669879400/Iabc123xyz"
user_id, bid = extract_ids_from_url(url)
# user_id = "1669879400"
# bid = "Iabc123xyz"
```

## 二、获取单条微博完整流程

### 2.1 主要方法

```python
def get_one_weibo_by_url(url):
    """根据URL获取单条微博的完整信息"""

    # 步骤1: 提取ID
    user_id, weibo_id_or_bid = extract_ids_from_url(url)

    # 步骤2: 如果是bid，需要转换为数字ID
    if weibo_id_or_bid and not weibo_id_or_bid.isdigit():
        # bid需要先获取用户微博列表来找到对应的数字ID
        # 或者直接用detail接口（如果支持）
        # 这里假设使用detail接口，它接受数字ID
        pass

    # 步骤3: 调用get_long_weibo获取完整数据
    weibo_id = weibo_id_or_bid if weibo_id_or_bid.isdigit() else None

    if weibo_id:
        return get_long_weibo(weibo_id)
    else:
        logger.error("无法从URL中提取有效的微博ID")
        return None
```

### 2.2 核心实现 - get_long_weibo

**这是 weibo-crawler 中的核心方法**：

```python
import json
import random
import time
import requests
from requests.adapters import HTTPAdapter

def get_long_weibo(weibo_id):
    """
    获取单条微博的完整内容
    适用于长微博和普通微博

    Args:
        weibo_id: 微博数字ID，如 "1234567890"

    Returns:
        OrderedDict: 解析后的微博数据
    """
    url = f"https://m.weibo.cn/detail/{weibo_id}"
    logger.info(f"正在获取微博: {url}")

    # 最多重试5次
    for i in range(5):
        try:
            # 添加随机延迟，模仿人类行为
            sleep(random.uniform(1.0, 2.5))

            # 发送请求
            response = session.get(url, headers=headers, verify=False)
            html = response.text

            # 从HTML中提取JSON数据
            # HTML格式: <script>...{"status": {...},"call": {...}}...</script>
            html = html[html.find('"status":'):]
            html = html[:html.rfind('"call"')]
            html = html[:html.rfind(",")]
            html = "{" + html + "}"

            # 解析JSON
            js = json.loads(html, strict=False)
            weibo_info = js.get("status")

            if weibo_info:
                # 成功获取微博数据
                weibo = parse_weibo(weibo_info)
                return weibo
            else:
                logger.warning(f"第 {i+1} 次尝试未获取到微博数据")
                continue

        except Exception as e:
            logger.error(f"第 {i+1} 次尝试失败: {e}")
            if i < 4:
                sleep(2)  # 失败后等待2秒再重试
            continue

    logger.error(f"获取微博 {weibo_id} 失败，已尝试5次")
    return None
```

### 2.3 完整的获取和解析流程

```python
def get_one_weibo(info):
    """
    获取一条微博的全部信息（包括转发微博）

    Args:
        info: 包含mblog字段的字典，通常是card_group中的元素
              info["mblog"] 包含微博基础数据

    Returns:
        OrderedDict: 完整的微博数据，包括转发的原微博
    """
    try:
        weibo_info = info["mblog"]
        weibo_id = weibo_info["id"]
        retweeted_status = weibo_info.get("retweeted_status")

        # 判断是否为长微博
        is_long = (
            True if weibo_info.get("pic_num") > 9
            else weibo_info.get("isLongText")
        )

        if retweeted_status and retweeted_status.get("id"):
            # === 转发微博 ===
            retweet_id = retweeted_status.get("id")
            is_long_retweet = retweeted_status.get("isLongText")

            # 处理转发部分
            if is_long:
                weibo = get_long_weibo(weibo_id)
                if not weibo:
                    weibo = parse_weibo(weibo_info)
            else:
                weibo = parse_weibo(weibo_info)

            # 处理被转发的原微博
            if is_long_retweet:
                retweet = get_long_weibo(retweet_id)
                if not retweet:
                    retweet = parse_weibo(retweeted_status)
            else:
                retweet = parse_weibo(retweeted_status)

            # 标准化原微博时间
            retweet["created_at"], retweet["full_created_at"] = \
                standardize_date(retweeted_status["created_at"])

            # 将原微博附加到转发微博
            weibo["retweet"] = retweet

        else:
            # === 原创微博 ===
            if is_long:
                weibo = get_long_weibo(weibo_id)
                if not weibo:
                    weibo = parse_weibo(weibo_info)
            else:
                weibo = parse_weibo(weibo_info)

        # 标准化时间
        weibo["created_at"], weibo["full_created_at"] = \
            standardize_date(weibo_info["created_at"])

        # 添加编辑信息
        edit_count = weibo_info.get("edit_count", 0)
        weibo["edited"] = edit_count > 0
        weibo["edit_count"] = edit_count

        return weibo

    except Exception as e:
        logger.exception(f"获取微博失败: {e}")
        return None
```

## 三、数据解析方法

### 3.1 parse_weibo - 解析微博数据

```python
from collections import OrderedDict
from lxml import etree

def parse_weibo(weibo_info):
    """解析微博原始数据为标准格式"""
    weibo = OrderedDict()

    # 1. 用户信息
    if weibo_info.get("user"):
        weibo["user_id"] = weibo_info["user"]["id"]
        weibo["screen_name"] = weibo_info["user"]["screen_name"]
    else:
        weibo["user_id"] = ""
        weibo["screen_name"] = ""

    # 2. 微博ID
    weibo["id"] = int(weibo_info["id"])
    weibo["bid"] = weibo_info["bid"]

    # 3. 微博正文（处理HTML）
    text_body = weibo_info["text"]
    selector = etree.HTML(text_body)
    weibo["text"] = extract_text(selector)  # 见下方

    # 4. 文章URL
    weibo["article_url"] = get_article_url(selector)

    # 5. 图片URL
    weibo["pics"] = get_pics(weibo_info)

    # 6. 视频URL
    weibo["video_url"] = get_video_url(weibo_info)

    # 7. Live Photo URL
    weibo["live_photo_url"] = get_live_photo_url(weibo_info)

    # 8. 地理位置
    weibo["location"] = get_location(selector)

    # 9. 发布时间（原始格式）
    weibo["created_at_raw"] = weibo_info["created_at"]

    # 10. 发布工具
    weibo["source"] = weibo_info["source"]

    # 11. 统计数据
    weibo["attitudes_count"] = string_to_int(
        weibo_info.get("attitudes_count", 0)
    )
    weibo["comments_count"] = string_to_int(
        weibo_info.get("comments_count", 0)
    )
    weibo["reposts_count"] = string_to_int(
        weibo_info.get("reposts_count", 0)
    )

    # 12. 话题和@用户
    weibo["topics"] = get_topics(selector)
    weibo["at_users"] = get_at_users(selector)

    return standardize_info(weibo)
```

### 3.2 extract_text - 提取纯文本

```python
def extract_text(selector, remove_html_tag=True):
    """从HTML中提取纯文本"""
    if remove_html_tag:
        text_list = selector.xpath("//text()")

        # 合并被分割的@用户和#话题
        text_list_modified = []
        for ele in range(len(text_list)):
            if ele > 0 and (
                text_list[ele-1].startswith(('@','#')) or
                text_list[ele].startswith(('@','#'))
            ):
                text_list_modified[-1] += text_list[ele]
            else:
                text_list_modified.append(text_list[ele])

        return "\n".join(text_list_modified)
    else:
        return selector.xpath("string(.)")
```

## 四、辅助方法

### 4.1 get_pics - 获取图片URL

```python
def get_pics(weibo_info):
    """获取微博原始图片URL，用逗号分隔"""
    if weibo_info.get("pics"):
        pic_info = weibo_info["pics"]
        pic_list = [
            pic['large']['url']
            for pic in pic_info
            if isinstance(pic, dict) and pic.get('large')
        ]
        return ",".join(pic_list)
    return ""
```

### 4.2 get_video_url - 获取视频URL

```python
def get_video_url(weibo_info):
    """获取微博视频URL"""
    video_url = ""
    if weibo_info.get("page_info"):
        if weibo_info["page_info"].get("type") == "video":
            media_info = (
                weibo_info["page_info"].get("urls") or
                weibo_info["page_info"].get("media_info")
            )
            if media_info:
                # 按清晰度优先级选择
                video_url = (
                    media_info.get("mp4_720p_mp4") or
                    media_info.get("mp4_hd_url") or
                    media_info.get("hevc_mp4_hd") or
                    media_info.get("mp4_sd_url") or
                    media_info.get("mp4_ld_mp4") or
                    media_info.get("stream_url_hd") or
                    media_info.get("stream_url")
                )
    return video_url
```

### 4.3 get_live_photo_url - 获取Live Photo URL

```python
def get_live_photo_url(weibo_info):
    """获取Live Photo视频URL，用分号分隔"""
    live_photo_list = weibo_info.get("live_photo", [])
    return ";".join(live_photo_list) if live_photo_list else ""
```

### 4.4 standardize_date - 标准化时间

```python
from datetime import datetime, timedelta

DTFORMAT = "%Y-%m-%dT%H:%M:%S"

def standardize_date(created_at):
    """标准化微博发布时间"""
    if "刚刚" in created_at:
        ts = datetime.now()
    elif "分钟" in created_at:
        minute = created_at[: created_at.find("分钟")]
        minute = timedelta(minutes=int(minute))
        ts = datetime.now() - minute
    elif "小时" in created_at:
        hour = created_at[: created_at.find("小时")]
        hour = timedelta(hours=int(hour))
        ts = datetime.now() - hour
    elif "昨天" in created_at:
        day = timedelta(days=1)
        ts = datetime.now() - day
    else:
        # 处理完整时间格式
        created_at = created_at.replace("+0800 ", "")
        ts = datetime.strptime(created_at, "%c")

    # 返回两种格式
    created_at_iso = ts.strftime(DTFORMAT)
    full_created_at = ts.strftime("%Y-%m-%d %H:%M:%S")

    return created_at_iso, full_created_at
```

### 4.5 string_to_int - 数字字符串转整数

```python
def string_to_int(string):
    """将"1.2万"等格式的字符串转换为整数"""
    if isinstance(string, int):
        return string
    elif string.endswith("万+"):
        string = string[:-2] + "0000"
    elif string.endswith("万"):
        string = float(string[:-1]) * 10000
    elif string.endswith("亿"):
        string = float(string[:-1]) * 100000000
    return int(string)
```

### 4.6 standardize_info - 标准化信息

```python
import sys

def standardize_info(weibo):
    """标准化信息，去除乱码"""
    for k, v in weibo.items():
        if (
            "bool" not in str(type(v)) and
            "int" not in str(type(v)) and
            "list" not in str(type(v))
        ):
            weibo[k] = (
                v.replace("\u200b", "")
                .encode(sys.stdout.encoding, "ignore")
                .decode(sys.stdout.encoding)
            )
    return weibo
```

## 五、完整示例

### 5.1 从URL下载单条微博

```python
def download_weibo_by_url(url):
    """完整的URL下载流程"""

    # 1. 提取ID
    user_id, weibo_id_or_bid = extract_ids_from_url(url)
    if not weibo_id_or_bid:
        logger.error("无法从URL提取微博ID")
        return None

    # 2. 如果是bid，尝试直接访问（部分接口支持）
    # 这里假设weibo_id_or_bid已经是数字ID
    weibo_id = weibo_id_or_bid

    # 3. 获取微博数据
    weibo = get_long_weibo(weibo_id)
    if not weibo:
        logger.error("获取微博失败")
        return None

    # 4. 打印结果
    print_weibo(weibo)

    # 5. 返回数据
    return weibo

def print_weibo(weibo):
    """打印微博信息"""
    logger.info("微博id：%d", weibo["id"])
    logger.info("微博正文：%s", weibo["text"])
    logger.info("原始图片url：%s", weibo["pics"])
    logger.info("微博位置：%s", weibo["location"])
    logger.info("发布时间：%s", weibo["created_at"])
    logger.info("发布工具：%s", weibo["source"])
    logger.info("点赞数：%d", weibo["attitudes_count"])
    logger.info("评论数：%d", weibo["comments_count"])
    logger.info("转发数：%d", weibo["reposts_count"])
    logger.info("话题：%s", weibo["topics"])
    logger.info("@用户：%s", weibo["at_users"])

    if weibo.get("retweet"):
        logger.info("*" * 50)
        logger.info("转发部分：")
        print_weibo(weibo["retweet"])

    logger.info("url：https://m.weibo.cn/detail/%d", weibo["id"])
```

### 5.2 使用示例

```python
# 示例1: 下载单条微博
url = "https://weibo.com/1669879400/Iabc123xyz"
weibo = download_weibo_by_url(url)

# 示例2: 批量下载
urls = [
    "https://weibo.com/1669879400/Iabc123xyz",
    "https://weibo.com/1669879400/Idef456uvw",
]

for url in urls:
    weibo = download_weibo_by_url(url)
    if weibo:
        # 保存到数据库或文件
        save_weibo(weibo)
    time.sleep(random.uniform(2, 4))  # 延迟2-4秒
```

## 六、错误处理和重试

### 6.1 完整的错误处理

```python
def get_long_weibo_with_retry(weibo_id, max_retries=5):
    """带完整错误处理的长微博获取"""

    url = f"https://m.weibo.cn/detail/{weibo_id}"

    for attempt in range(max_retries):
        try:
            sleep(random.uniform(1.0, 2.5))
            response = session.get(url, headers=headers, verify=False, timeout=10)
            response.raise_for_status()

            html = response.text
            html = html[html.find('"status":'):]
            html = html[:html.rfind('"call"')]
            html = html[:html.rfind(",")]
            html = "{" + html + "}"

            js = json.loads(html, strict=False)
            weibo_info = js.get("status")

            if weibo_info:
                return parse_weibo(weibo_info)
            else:
                logger.warning(f"第{attempt+1}次尝试：未获取到数据")
                if attempt < max_retries - 1:
                    sleep(2)
                continue

        except requests.exceptions.Timeout:
            logger.error(f"第{attempt+1}次：请求超时")
            if attempt < max_retries - 1:
                sleep(3)
        except requests.exceptions.HTTPError as e:
            logger.error(f"第{attempt+1}次：HTTP错误 {e.response.status_code}")
            if e.response.status_code == 418:
                logger.error("被限流，需要等待较长时间")
                sleep(60)  # 等待60秒
            elif attempt < max_retries - 1:
                sleep(5)
        except json.JSONDecodeError as e:
            logger.error(f"第{attempt+1}次：JSON解析失败 {e}")
            if attempt < max_retries - 1:
                sleep(2)
        except Exception as e:
            logger.error(f"第{attempt+1}次：未知错误 {e}")
            if attempt < max_retries - 1:
                sleep(2)

    logger.error(f"获取微博{weibo_id}失败，已重试{max_retries}次")
    return None
```

## 七、总结

**关键要点**：
1. ✅ 使用 `https://m.weibo.cn/detail/{id}` 接口
2. ✅ 从HTML中提取 `"status"` 对象
3. ✅ 支持长微博和普通微博
4. ✅ 自动处理转发微博的递归结构
5. ✅ 重试机制：最多5次，每次间隔1-2.5秒
6. ✅ 随机延迟模仿人类行为
7. ✅ 完整的错误处理和日志记录

**迁移建议**：
- 保持接口URL格式一致
- 保持数据解析逻辑一致
- 保持重试和延迟机制一致
- 可直接用于你的 WeiboCollectionCategorizer 项目
