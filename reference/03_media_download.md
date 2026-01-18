# 多媒体下载接口和格式规范

> 从 weibo-crawler 项目提取的图片、视频、Live Photo下载逻辑

## 一、多媒体URL格式

### 1.1 图片URL

**单图格式**：
```
https://wx1.sinaimg.cn/large/0068k3CTgy1hjk123.jpg
```

**多图格式**（逗号分隔）：
```
https://wx1.sinaimg.cn/large/0068k3CTgy1hjk123.jpg,https://wx2.sinaimg.cn/large/0068k3CTgy1hjk124.jpg,https://wx3.sinaimg.cn/large/0068k3CTgy1hjk125.jpg
```

**图片尺寸优先级**：
```python
# 按尺寸优先级选择URL
pic['large']['url']   # 大图（推荐）
pic['original']['url'] # 原图（最大）
pic['url']             # 小图
```

### 1.2 视频URL

**单个视频**：
```
https://us.sinaimg.cn/video/00123456.mp4?label=mp4_720p&template=720p.mp4
```

**清晰度优先级**：
```python
# 按清晰度从高到低选择
"mp4_720p_mp4"      # 720p高清（最优先）
"mp4_hd_url"        # 高清
"hevc_mp4_hd"       # HEVC高清
"mp4_sd_url"        # 标清
"mp4_ld_mp4"        # 流畅
"stream_url_hd"     # HD流
"stream_url"        # 普通流
```

### 1.3 Live Photo URL

**Live Photo格式**（分号分隔）：
```
https://us.sinaimg.cn/video/00123456.mp4;https://us.sinaimg.cn/video/00123457.mp4
```

**特点**：
- Live Photo = 静态图片 + 动态视频
- 静态图片在 `pics` 字段中
- 动态视频在 `live_photo` 字段中（用分号分隔）

## 二、文件命名规则

### 2.1 基本命名格式

```python
file_prefix = created_at[:11].replace("-", "") + "_" + str(weibo_id)

# 示例
created_at = "2024-01-15T10:30:00"
weibo_id = 1234567890
file_prefix = "20240115_1234567890"
```

### 2.2 图片命名

```python
# 单图
file_name = file_prefix + ".jpg"
# 例如: 20240115_1234567890.jpg

# 多图
file_name = file_prefix + "_" + str(index) + ".jpg"
# 例如:
#   20240115_1234567890_1.jpg
#   20240115_1234567890_2.jpg
#   20240115_1234567890_3.jpg
```

### 2.3 视频命名

```python
# 单个视频
file_name = file_prefix + ".mp4"
# 例如: 20240115_1234567890.mp4

# 多个视频
file_name = file_prefix + "_" + str(index) + ".mp4"
# 例如: 20240115_1234567890_1.mp4
```

### 2.4 Live Photo命名

```python
# 单个Live Photo
file_name = file_prefix + ".mov"  # 或 .mp4
# 例如: 20240115_1234567890.mov

# 多个Live Photo
file_name = file_prefix + "_" + str(index) + ".mov"
# 例如: 20240115_1234567890_1.mov
```

## 三、下载流程

### 3.1 主下载函数

```python
def download_files(file_type, weibo_type, weibo_list, wrote_count):
    """
    批量下载媒体文件

    Args:
        file_type: 媒体类型 "img" | "video" | "live_photo"
        weibo_type: 微博类型 "original" | "retweet"
        weibo_list: 微博列表
        wrote_count: 已写入的微博数量（从该位置开始）
    """
    # 1. 确定描述信息
    if file_type == "img":
        describe = "图片"
        key = "pics"
    elif file_type == "video":
        describe = "视频"
        key = "video_url"
    elif file_type == "live_photo":
        describe = "Live Photo视频"
        key = "live_photo_url"
    else:
        return

    if weibo_type == "original":
        describe = "原创微博" + describe
    else:
        describe = "转发微博" + describe

    logger.info(f"即将进行{describe}下载")

    # 2. 创建保存目录
    file_dir = get_filepath(file_type)
    file_dir = os.path.join(file_dir, describe)

    if not os.path.isdir(file_dir):
        os.makedirs(file_dir)

    # 3. 检查是否有文件需要下载
    has_files = False
    for w in weibo_list[wrote_count:]:
        if weibo_type == "retweet":
            if w.get("retweet"):
                w = w["retweet"]
            else:
                continue
        if w.get(key):
            has_files = True
            break

    if not has_files:
        logger.info(f"没有{describe}需要下载")
        return

    # 4. 逐个下载
    for w in tqdm(weibo_list[wrote_count:], desc="Download progress"):
        if weibo_type == "retweet":
            if w.get("retweet"):
                w = w["retweet"]
            else:
                continue

        if w.get(key):
            handle_download(file_type, file_dir, w.get(key), w)

    logger.info(f"{describe}下载完毕，保存路径: {file_dir}")
```

### 3.2 处理下载逻辑

```python
def handle_download(file_type, file_dir, urls, weibo):
    """
    处理单个微博的媒体下载

    Args:
        file_type: "img" | "video" | "live_photo"
        file_dir: 保存目录
        urls: URL字符串（逗号或分号分隔）
        weibo: 微博数据字典
    """
    file_prefix = weibo["created_at"][:11].replace("-", "") + "_" + str(weibo["id"])

    if file_type == "img":
        # === 图片下载 ===
        if "," in urls:
            # 多图
            url_list = urls.split(",")
            for i, url in enumerate(url_list):
                index = url.rfind(".")
                if len(url) - index >= 5:
                    file_suffix = ".jpg"
                else:
                    file_suffix = url[index:]

                file_name = file_prefix + "_" + str(i + 1) + file_suffix
                file_path = os.path.join(file_dir, file_name)
                download_one_file(
                    url,
                    file_path,
                    file_type,
                    weibo["id"],
                    weibo["created_at"]
                )
        else:
            # 单图
            index = urls.rfind(".")
            if len(urls) - index > 5:
                file_suffix = ".jpg"
            else:
                file_suffix = urls[index:]

            file_name = file_prefix + file_suffix
            file_path = os.path.join(file_dir, file_name)
            download_one_file(
                urls,
                file_path,
                file_type,
                weibo["id"],
                weibo["created_at"]
            )

    elif file_type == "video" or file_type == "live_photo":
        # === 视频/Live Photo下载 ===
        file_suffix = ".mp4"

        if ";" in urls:
            # 多个视频
            url_list = urls.split(";")
            for i, url in enumerate(url_list):
                if url.endswith(".mov"):
                    file_suffix = ".mov"

                file_name = file_prefix + "_" + str(i + 1) + file_suffix
                file_path = os.path.join(file_dir, file_name)
                download_one_file(
                    url,
                    file_path,
                    file_type,
                    weibo["id"],
                    weibo["created_at"]
                )
        else:
            # 单个视频
            if urls.endswith(".mov"):
                file_suffix = ".mov"

            file_name = file_prefix + file_suffix
            file_path = os.path.join(file_dir, file_name)
            download_one_file(
                urls,
                file_path,
                file_type,
                weibo["id"],
                weibo["created_at"]
            )
```

## 四、单个文件下载

### 4.1 核心下载函数

```python
import os
import re
import requests
from requests.adapters import HTTPAdapter

def download_one_file(url, file_path, file_type, weibo_id, created_at):
    """
    下载单个文件

    Args:
        url: 下载URL
        file_path: 保存路径
        file_type: 文件类型 "img" | "video" | "live_photo"
        weibo_id: 微博ID
        created_at: 发布时间（用于EXIF和文件时间）
    """
    try:
        # 1. 检查文件是否已存在
        if os.path.isfile(file_path):
            logger.debug(f"文件已存在，跳过: {file_path}")
            return

        # 2. 创建会话，配置重试
        s = requests.Session()
        adapter = HTTPAdapter(max_retries=5)
        s.mount('http://', adapter)
        s.mount('https://', adapter)

        # 3. 下载文件，最多重试3次
        MAX_TRY_COUNT = 3
        detected_extension = None
        success = False

        for try_count in range(MAX_TRY_COUNT):
            try:
                response = s.get(
                    url,
                    headers=headers,
                    timeout=(5, 10),  # (连接超时, 读取超时)
                    verify=False
                )
                response.raise_for_status()
                downloaded = response.content

                # 4. 检测文件类型
                detected_extension = detect_file_type(
                    downloaded,
                    url,
                    response.headers
                )

                # 5. 动态调整文件扩展名
                if detected_extension:
                    file_path = re.sub(r'\.\w+$', detected_extension, file_path)

                # 6. 检查文件完整性（JPEG/PNG）
                if not verify_file_integrity(downloaded, detected_extension):
                    logger.debug(f"文件不完整，重试: {url} ({try_count+1}/{MAX_TRY_COUNT})")
                    continue

                # 7. 保存文件
                if not os.path.isfile(file_path):
                    with open(file_path, "wb") as f:
                        f.write(downloaded)
                    logger.debug(f"保存文件: {file_path}")

                    # 8. 写入EXIF时间（仅JPEG）
                    if detected_extension in ['.jpg', '.jpeg']:
                        write_exif_time(file_path, created_at)

                    # 9. 修改文件系统时间
                    set_file_time(file_path, created_at)

                success = True
                logger.debug(f"下载成功: {url}")
                break

            except requests.exceptions.RequestException as e:
                logger.error(f"请求失败 ({try_count+1}/{MAX_TRY_COUNT}): {e}")
                sleep(2 ** try_count)  # 指数退避
            except Exception as e:
                logger.error(f"下载出错: {e}")
                break

        # 10. 失败记录
        if not success:
            record_download_failure(weibo_id, file_path, url)

    except Exception as e:
        logger.exception(f"下载过程发生异常: {e}")
        record_download_failure(weibo_id, file_path, url)
```

### 4.2 文件类型检测

```python
def detect_file_type(downloaded, url, response_headers):
    """
    通过多种方式检测文件类型（实际代码实现）

    Returns:
        str: 文件扩展名，如 ".jpg" 或 None
    """
    # 1. 通过 Magic Number 检测（仅 JPEG 和 PNG 完整性验证）
    if downloaded.startswith(b'\xFF\xD8\xFF'):
        # JPEG 文件
        if not downloaded.endswith(b'\xff\xd9'):
            return None  # 文件不完整
        return '.jpg'

    elif downloaded.startswith(b'\x89PNG\r\n\x1A\n'):
        # PNG 文件
        if not downloaded.endswith(b'IEND\xaeB`\x82'):
            return None  # 文件不完整
        return '.png'

    # 2. 其他类型，从 URL 推断
    url_path = url.split('?')[0]  # 去除URL中的参数
    inferred_extension = os.path.splitext(url_path)[1].lower().strip('.')

    if inferred_extension in ['mp4', 'mov', 'webm', 'gif', 'bmp', 'tiff']:
        return '.' + inferred_extension

    # 3. 从 Content-Type 推断
    content_type = response_headers.get('Content-Type', '').lower()
    if 'image/jpeg' in content_type:
        return '.jpg'
    elif 'image/png' in content_type:
        return '.png'
    elif 'video/mp4' in content_type:
        return '.mp4'
    elif 'video/quicktime' in content_type:
        return '.mov'
    elif 'video/webm' in content_type:
        return '.webm'
    elif 'image/gif' in content_type:
        return '.gif'

    # 4. 使用原有扩展名
    return '.' + inferred_extension if inferred_extension else ''
```

### 4.3 文件完整性验证

```python
def verify_file_integrity(downloaded, extension):
    """验证文件是否完整"""
    if extension == '.jpg':
        # JPEG文件必须以 FF D9 结尾
        return downloaded.endswith(b'\xff\xd9')
    elif extension == '.png':
        # PNG文件必须以 IEND chunk 结尾
        return downloaded.endswith(b'IEND\xaeB`\x82')
    else:
        # 其他格式不验证
        return True
```

## 五、元数据处理

### 5.1 写入EXIF时间

```python
import piexif

def write_exif_time(self, file_path, time_str):
    """
    写入JPG EXIF DateTimeOriginal（受配置控制）

    Args:
        file_path: 图片文件路径
        time_str: 时间字符串 "2024-01-15T10:30:00"

    配置项：
        self.write_time_in_exif: 是否写入EXIF时间 (0|1)
    """
    if self.write_time_in_exif:
        try:
            # 转换时间格式: "2024-01-15T10:30:00" -> "2024:01:15 10:30:00"
            exif_time = time_str.replace("-", ":").replace("T", " ")[:19]

            # 创建EXIF数据
            exif_dict = {
                "Exif": {
                    piexif.ExifIFD.DateTimeOriginal: exif_time
                }
            }

            # 写入EXIF
            exif_bytes = piexif.dump(exif_dict)
            piexif.insert(exif_bytes, file_path)

            logger.debug(f"[EXIF] 已写入时间: {exif_time} -> {file_path}")

        except Exception as e:
            logger.debug(f"EXIF写入跳过或失败: {e}")
```

### 5.2 修改文件系统时间

```python
import os
import time

def set_file_time(self, file_path, time_str):
    """
    修改文件系统时间（访问时间和修改时间）（受配置控制）

    Args:
        file_path: 文件路径
        time_str: 时间字符串 "2024-01-15T10:30:00"

    配置项：
        self.change_file_time: 是否修改文件时间 (0|1)
    """
    if self.change_file_time:
        try:
            # 兼容带 T 或不带 T 的格式
            clean_time = time_str.replace("T", " ")

            # 转换为时间戳
            tick = time.mktime(
                time.strptime(clean_time, "%Y-%m-%d %H:%M:%S")
            )

            # 同时修改访问时间和修改时间
            os.utime(file_path, (tick, tick))

            logger.debug(f"[FILE] 已修改时间: {clean_time} -> {file_path}")

        except Exception as e:
            logger.debug(f"修改文件系统时间失败: {e}")
```

## 六、下载失败处理

### 6.1 记录失败信息

```python
def record_download_failure(weibo_id, file_path, url):
    """记录下载失败的文件（实际代码实现）"""
    error_dir = os.path.dirname(file_path)
    error_file = os.path.join(error_dir, "not_downloaded.txt")

    # 生成原始微博URL
    original_url = f"https://m.weibo.cn/detail/{weibo_id}"

    # 写入错误文件（两种格式）
    with open(error_file, "ab") as f:
        # 格式1：重试成功但最终失败（无 original_url）
        # error_entry = f"{weibo_id}:{file_path}:{url}\n"

        # 格式2：异常直接失败（有 original_url）
        error_entry = f"{weibo_id}:{file_path}:{url}:{original_url}\n"

        f.write(error_entry.encode(sys.stdout.encoding))

    logger.debug(f"记录下载失败: {error_file}")
```

### 6.2 错误文件格式

实际代码根据失败场景使用两种格式：

**格式1：重试后失败**（weibo.py:818）
```
weibo_id:file_path:url
```
示例：
```
1234567890:/path/to/file1.jpg:https://wx1.sinaimg.cn/large/abc.jpg
```

**格式2：异常直接失败**（weibo.py:826）
```
weibo_id:file_path:url:original_url
```
示例：
```
1234567891:/path/to/file2.mp4:https://us.sinaimg.cn/video/def.mp4:https://m.weibo.cn/detail/1234567891
```

**格式说明**：
- 格式1：重试3次后仍然失败，但未抛出异常
- 格式2：下载过程中直接抛出异常
- `original_url` 可用于在浏览器中直接查看原始微博

## 七、配置选项

### 7.1 下载配置

```python
config = {
    # 图片下载
    "original_pic_download": 1,        # 下载原创微博图片 (0|1)
    "retweet_pic_download": 0,          # 下载转发微博图片 (0|1)

    # 视频下载
    "original_video_download": 1,       # 下载原创微博视频 (0|1)
    "retweet_video_download": 0,        # 下载转发微博视频 (0|1)

    # Live Photo下载
    "original_live_photo_download": 1,  # 下载原创Live Photo (0|1)
    "retweet_live_photo_download": 0,   # 下载转发Live Photo (0|1)

    # 元数据处理
    "write_time_in_exif": 1,            # 写入EXIF时间 (0|1)
    "change_file_time": 1,              # 修改文件时间 (0|1)

    # SQLite数据库支持
    "write_mode": "txt",                # 写入模式："txt" | "sqlite" | "txt,sqlite"
    "store_binary_in_sqlite": 1,        # 在SQLite中存储二进制数据 (0|1)
}
```

**配置说明**：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `original_pic_download` | 是否下载原创微博图片 | 1 |
| `retweet_pic_download` | 是否下载转发微博图片 | 0 |
| `original_video_download` | 是否下载原创微博视频 | 1 |
| `retweet_video_download` | 是否下载转发微博视频 | 0 |
| `original_live_photo_download` | 是否下载原创Live Photo | 1 |
| `retweet_live_photo_download` | 是否下载转发Live Photo | 0 |
| `write_time_in_exif` | 是否写入EXIF时间 | 1 |
| `change_file_time` | 是否修改文件系统时间 | 1 |
| `write_mode` | 数据存储方式 | "txt" |
| `store_binary_in_sqlite` | 是否在SQLite中存储文件二进制 | 1 |

### 7.2 SQLite数据库表结构

当启用 SQLite 模式时，会创建 `bins` 表存储文件信息：

```sql
CREATE TABLE IF NOT EXISTS bins (
    weibo_id VARCHAR(20),      -- 微博ID
    ext VARCHAR(10),           -- 文件扩展名（如 .jpg, .mp4）
    data BLOB,                 -- 文件二进制数据（可选）
    path VARCHAR(500),         -- 文件保存路径
    url VARCHAR(500)           -- 原始下载URL
);
```

**使用场景**：
- `store_binary_in_sqlite = 1`：文件既保存到磁盘，也存储在数据库中
- `store_binary_in_sqlite = 0`：仅保存文件路径和URL到数据库

### 7.3 目录结构

```
weibo/
├── {用户名}/
│   ├── img/
│   │   ├── 原创微博图片/
│   │   │   ├── 20240115_1234567890_1.jpg
│   │   │   └── 20240115_1234567890_2.jpg
│   │   └── 转发微博图片/
│   │       └── 20240115_1234567891_1.jpg
│   ├── video/
│   │   ├── 原创微博视频/
│   │   │   └── 20240115_1234567890.mp4
│   │   └── 转发微博视频/
│   ├── live_photo/
│   │   ├── 原创微博Live Photo视频/
│   │   │   ├── 20240115_1234567890_1.mov
│   │   │   └── 20240115_1234567890_2.mov
│   │   └── 转发微博Live Photo视频/
```

## 八、完整示例

### 8.1 下载单条微博的所有媒体

```python
def download_weibo_media(weibo, download_dir, config):
    """下载单条微博的所有媒体文件"""

    # 1. 下载原创图片
    if config["original_pic_download"] and weibo.get("pics"):
        handle_download(
            "img",
            os.path.join(download_dir, "img", "原创微博图片"),
            weibo["pics"],
            weibo
        )

    # 2. 下载原创视频
    if config["original_video_download"] and weibo.get("video_url"):
        handle_download(
            "video",
            os.path.join(download_dir, "video", "原创微博视频"),
            weibo["video_url"],
            weibo
        )

    # 3. 下载原创Live Photo
    if config["original_live_photo_download"] and weibo.get("live_photo_url"):
        handle_download(
            "live_photo",
            os.path.join(download_dir, "live_photo", "原创微博Live Photo视频"),
            weibo["live_photo_url"],
            weibo
        )

    # 4. 下载转发媒体的图片/视频/Live Photo
    if weibo.get("retweet"):
        retweet = weibo["retweet"]

        if config["retweet_pic_download"] and retweet.get("pics"):
            handle_download(
                "img",
                os.path.join(download_dir, "img", "转发微博图片"),
                retweet["pics"],
                retweet
            )

        if config["retweet_video_download"] and retweet.get("video_url"):
            handle_download(
                "video",
                os.path.join(download_dir, "video", "转发微博视频"),
                retweet["video_url"],
                retweet
            )

        if config["retweet_live_photo_download"] and retweet.get("live_photo_url"):
            handle_download(
                "live_photo",
                os.path.join(download_dir, "live_photo", "转发微博Live Photo视频"),
                retweet["live_photo_url"],
                retweet
            )
```

## 九、总结

### 9.1 关键要点

1. ✅ **图片URL用逗号 `,` 分隔**
2. ✅ **Live Photo URL用分号 `;` 分隔**
3. ✅ **文件命名**：`{日期}_{微博ID}[_{序号}].{扩展名}`
4. ✅ **文件类型检测**：JPEG/PNG 完整性验证，其他格式依赖 URL 和 Content-Type
5. ✅ **视频清晰度优先级**：720p → 高清 → 标清 → 流畅
6. ✅ **EXIF时间写入**：受配置控制，仅 JPEG 格式
7. ✅ **文件系统时间修改**：受配置控制，所有格式
8. ✅ **下载失败记录**：两种格式（重试失败 / 异常失败）
9. ✅ **重试机制**：最多3次，指数退避
10. ✅ **SQLite支持**：可选的文件记录和二进制存储

### 9.2 实际代码与文档的差异说明

| 项目 | 文档描述 | 实际代码实现 |
|------|----------|-------------|
| 文件类型检测 | 列出多种格式的 Magic Number | 仅实现 JPEG/PNG 完整性检测，其他用 URL/Content-Type |
| EXIF写入 | 无条件写入 | 受 `write_time_in_exif` 配置控制 |
| 文件时间修改 | 无条件修改 | 受 `change_file_time` 配置控制 |
| 错误记录格式 | 统一格式 | 两种格式（重试失败/异常失败） |
| 数据存储 | 仅文件系统 | 支持 SQLite 数据库存储 |

### 9.3 迁移到 WeiboCollectionCategorizer

**可直接复用的部分**：
- ✅ URL 分隔符格式（逗号、分号）
- ✅ 文件命名规则
- ✅ 下载流程和重试机制
- ✅ 文件类型检测逻辑
- ✅ 元数据处理（EXIF、文件时间）
- ✅ 错误处理和记录

**需要调整的部分**：
- 🔧 EXIF 和文件时间写入改为可选（添加配置控制）
- 🔧 错误记录格式支持两种模式
- 🔧 考虑是否需要 SQLite 支持
- 🔧 文件类型检测可采用渐进式策略（优先检测常用格式）
