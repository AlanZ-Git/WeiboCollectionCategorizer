# weibo-crawler 参考文档索引

> 本目录包含从 weibo-crawler 项目提取的核心代码和接口规范,供新项目开发时参考。
>
> **说明**: 文档1-3基于weibo-crawler项目提取,文档4为另一项目自行实现(weibo-crawler无收藏功能)

## 文档索引

### 1. [微博数据原始格式和API接口](./01_weibo_data_format.md)

**涵盖内容**:
- 微博API接口格式(用户列表、单条微博、评论、转发)
- 微博数据结构(原始JSON + 解析后的标准格式)
- 关键字段说明(ID、时间、图片、视频URL)
- HTTP请求配置(Headers、Cookie、频率控制)
- 数据解析技巧(HTML处理、话题提取、@用户)
- 错误处理机制(验证码、重试、Cookie失效)

**适用场景**:
- 理解微博API的数据格式
- 设计数据库表结构
- 实现数据解析器

---

### 2. [根据URL下载微博的方法](./02_download_weibo_by_url.md)

**涵盖内容**:
- 支持的URL格式(m.weibo.cn、weibo.com、weibo.cn)
- ID提取方法(user_id、bid、weibo_id)
- 核心方法 `get_long_weibo` 完整实现
- 完整的获取和解析流程(含转发微博)
- 数据解析方法(parse_weibo、文本提取、时间标准化)
- 辅助方法(图片/视频/Live Photo URL提取)
- 错误处理和重试机制

**适用场景**:
- 实现单条微博下载功能
- 处理各种微博URL格式
- 实现收藏微博的详细内容获取

**参考关系**: 依赖文档1的数据格式

---

### 3. [多媒体下载接口和格式规范](./03_media_download.md)

**涵盖内容**:
- 多媒体URL格式(图片、视频、Live Photo)
- 文件命名规则(日期_微博ID_序号)
- 下载流程(批量下载、单个文件下载)
- 文件类型检测(Magic Number、URL、Content-Type)
- 文件完整性验证(JPEG/PNG)
- 元数据处理(EXIF时间、文件系统时间)
- 下载失败处理(错误记录、重试)
- 配置选项(原创/转发、EXIF、文件时间、SQLite)
- 实际代码实现说明

**适用场景**:
- 实现媒体下载器
- 处理图片、视频、Live Photo
- 实现断点续传和重试机制
- 理解weibo-crawler的实际实现细节

**参考关系**: 依赖文档1和文档2中的数据获取方法

---

### 4. [获取用户收藏微博的方法](./04_favorites_fetch.md)

**涵盖内容**:
- 收藏列表API接口(weibo.com/ajax/favorites/all_fav)
- 核心获取函数(WeiboAPIClient.fetch_favorites)
- Cookie有效性检查(check_cookie_valid)
- 完整获取流程(批量、分页)
- 数据解析和媒体提取
- 完整代码示例和错误处理
- 与WeiboCollectionCategorizer项目架构对应关系

**适用场景**:
- 实现收藏微博功能
- 获取用户收藏列表
- 与项目现有架构集成

**参考关系**:
- 依赖文档1的数据格式
- 依赖文档2的数据解析方法
- 依赖文档3的媒体下载方法

**重要说明**:
- 本文档内容不属于 weibo-crawler 项目
- weibo-crawler 本身没有实现收藏功能
- 基于 WeiboCollectionCategorizer v2.0 重构版本实现
- API地址为 weibo.com(非m.weibo.cn)

---

## 文档依赖关系

```
01_weibo_data_format.md (数据格式基础)
    ↓
02_download_weibo_by_url.md (数据获取与解析)
    ↓
03_media_download.md (媒体文件下载)

04_favorites_fetch.md (独立功能,依赖上述文档)
```

## 使用建议

**当需要实现不同功能时,查阅以下文档组合:**

| 目标功能 | 需要查阅的文档 |
|---------|--------------|
| 理解微博API数据格式 | 01 |
| 实现单条微博获取 | 01, 02 |
| 实现媒体文件下载 | 01, 02, 03 |
| 实现收藏功能 | 01, 02, 03, 04 |
| 设计数据库表结构 | 01 |
| 实现数据解析器 | 01, 02 |

## 源项目说明

本参考文档基于 [weibo-crawler](https://github.com/dataabc/weibo-crawler) 项目提取。

**weibo-crawler** 是一个功能完善的微博数据采集工具,本项目在实现过程中参考了其核心逻辑和数据格式。

原始项目代码存放在 `weibo-crawler/` 目录,可查阅 `weibo-crawler/README.md` 了解项目详情。
