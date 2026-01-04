# CLAUDE.md

本文件为Claude Code (claude.ai/code) 在此代码仓库中工作时提供指导。

---

## 📋 项目当前状态 (v2.0 重构)

### 基本信息
- **当前分支**: `rebuild_cc`
- **重构进度**: 核心架构100%完成
- **下一阶段**: CLI层实现
- **详细进度**: 见 [REFACTOR_PROGRESS.md](REFACTOR_PROGRESS.md)

### 重构目标
使用SQLite数据库替代CSV,采用清晰的分层架构,提高可维护性和可扩展性。

---

## 🏗️ 架构设计

### 分层架构 (v2.0)
```
CLI层 (main.py) → 服务层 (services/) → 核心业务层 (core/) → 基础设施层 (infrastructure/)
                                                            ↓
                                                    数据访问层 (repositories/)
                                                            ↓
                                                      SQLite数据库
```

### 核心模块 (已完成 ✅)

#### 1. 基础设施层 (infrastructure/)
- **storage/path_manager.py** - 统一路径管理
  - 管理所有文件路径(base/media/weibo/logs/db)
  - 自动创建目录结构
  - 从setting.json读取配置

- **database/connection.py** - 数据库连接管理
  - 上下文管理器管理连接
  - 自动commit/rollback
  - 支持事务保护

- **database/migrations.py** - 数据库迁移
  - 创建3张表: tasks/weibos/media_files
  - 索引优化
  - 数据库信息查询

#### 2. 数据访问层 (infrastructure/database/repositories/)
- **task_repository.py** - 任务CRUD和查询
- **weibo_repository.py** - 微博CRUD和搜索
- **media_file_repository.py** - 媒体文件管理

#### 3. 数据模型层 (core/models/)
- **task.py** - Task模型和枚举类型(TaskType/TaskStatus)
- **weibo.py** - Weibo微博模型
- **media_file.py** - MediaFile媒体文件模型(MediaType/DownloadStatus)

#### 4. 服务层 (services/)
- **task_service.py** - 任务管理服务
  - 添加任务、处理任务、批量处理、重试机制
- **weibo_service.py** - 微博处理服务
  - 保存微博、搜索、分类管理、统计
- **media_downloader_service.py** - 媒体下载服务
  - 媒体文件记录、下载状态管理

#### 5. 核心业务层 (core/)
- **crawler/weibo_api.py** - 微博API客户端
  - 单条微博获取、收藏列表获取
  - 重试机制、延迟控制(模仿人类操作)

- **parser/weibo_parser.py** - 数据解析器
  - 文本清理、话题提取、媒体URL提取
  - 转发微博解析

- **downloader/media_downloader.py** - 媒体下载器
  - 图片/视频/LivePhoto下载
  - 重试机制、进度控制

#### 6. 参考代码 (legacy/)
- 旧版本代码已移至legacy/目录供参考
- 新代码不依赖legacy,完全独立实现

---

## 📦 数据库设计

### 表结构
```sql
-- 任务队列表
tasks (id, url, task_type, status, retry_count, error_message, ...)

-- 微博表
weibos (id, user_id, weibo_id, bid, text, source_url, is_retweet,
        category, tags, raw_data, ...)

-- 媒体文件表
media_files (id, weibo_id, media_type, original_url, local_path,
              download_status, ...)
```

详细设计见: [design/STRUCTURE.MD](design/STRUCTURE.MD)

---

## 🚀 快速开始指南

### 1. 环境准备
```bash
# 确保在rebuild_cc分支
git checkout rebuild_cc

# Python环境: 3.12+
# 环境路径: C:/ProgramData/anaconda3/envs/current
```

### 2. 初始化数据库
```bash
# 设置编码(Git Bash)
export PYTHONIOENCODING=utf-8

# 运行初始化脚本
C:/ProgramData/anaconda3/envs/current/python.exe scripts/init_database.py
```

### 3. 配置Cookie
编辑 `config/setting.json`:
```json
{
    "download_path": "C:\\Code\\tmp",
    "cookie": "你的微博Cookie"
}
```

**Cookie获取方式**:
1. 访问 https://m.weibo.cn 并登录
2. 按F12打开开发者工具
3. 切换到Network标签
4. 刷新页面,找到任意请求
5. 在Headers中找到Cookie并复制

---

## 📝 下一步开发任务

### 主要任务: 实现CLI层
**目标**: 让所有已完成的模块能够通过命令行使用。

#### 1. 创建 `cli/commands.py`
实现命令处理器:
- `add` - 添加任务
- `run` - 运行任务
- `favorites` - 爬取收藏
- `export` - 导出数据

#### 2. 重写 `main.py`
- 使用argparse实现CLI
- 集成所有服务
- 保持与legacy版本用户体验一致

#### 3. 测试
- 单元测试
- 集成测试(需要用户提供cookie)

---

## 🔍 代码使用示例

### 使用TaskService
```python
from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.repositories.task_repository import TaskRepository
from services.task_service import TaskService

# 初始化
path_manager = PathManager()
db = DatabaseConnection(str(path_manager.get_db_path()))
task_repo = TaskRepository(db)
task_service = TaskService(task_repo)

# 添加任务
task = task_service.add_task(
    url="https://weibo.com/123/abc",
    notes="测试任务"
)

# 获取待处理任务
pending_tasks = task_service.get_pending_tasks()
```

### 使用WeiboService + API客户端
```python
from core.crawler.weibo_api import WeiboAPIClient
from core.parser.weibo_parser import WeiboParser
from services.weibo_service import WeiboService

# 初始化
api_client = WeiboAPIClient(cookie="你的cookie")
parser = WeiboParser()
weibo_service = WeiboService(weibo_repo)

# 爬取单条微博
user_id, weibo_id = api_client.extract_ids_from_url(url)
raw_data = api_client.fetch_single_weibo(user_id, weibo_id)
weibo = parser.parse(raw_data)

# 保存到数据库
weibo_id = weibo_service.save_weibo(weibo, update_if_exists=True)
```

### 使用MediaDownloaderService
```python
from core.downloader.media_downloader import MediaDownloader
from services.media_downloader_service import MediaDownloaderService

# 初始化
downloader = MediaDownloader(path_manager, config=DownloadConfig())
download_service = MediaDownloaderService(media_repo, path_manager)

# 下载媒体文件
media_urls = ["http://...", "http://..."]
downloaded = downloader.download_media_list(
    urls=media_urls,
    media_type=MediaType.IMAGE,
    user_id=123,
    bid="abc"
)
```

---

## 📚 重要文档

1. **[REFACTOR_PROGRESS.md](REFACTOR_PROGRESS.md)** - 详细进度追踪
   - 当前已完成的工作
   - 下一步任务清单
   - Git提交历史

2. **[design/STRUCTURE.MD](design/STRUCTURE.MD)** - 架构设计文档
   - 分层架构说明
   - 数据库设计
   - 数据流向图

3. **[README.md](README.md)** - 项目说明
   - 功能介绍
   - 技术架构
   - 使用示例

---

## ⚠️ 重要注意事项

### 开发规范
1. **使用中文与用户交互**
2. **Python命令**: 必须使用 `export PYTHONIOENCODING=utf-8 && C:/ProgramData/anaconda3/envs/current/python.exe ...`
3. **请求频率控制**: 每秒1-2次请求,添加1-3秒随机延迟,模仿人类操作
4. **不要高频请求**: 保护账号安全

### 安全策略
- ✅ 请求频率: 每秒1-2次
- ✅ 随机延迟: 1-3秒
- ✅ 遵守微博API规则
- ❌ 不要并发爬取
- ❌ 不要高频请求

### Cookie管理
- 测试时需要用户提供cookie
- Cookie失效时暂停,等待用户更新
- 不要在代码中硬编码cookie

---

## 🎯 关键文件路径

### 配置和脚本
- `config/setting.json` - 配置文件(cookie和下载路径)
- `scripts/init_database.py` - 数据库初始化脚本

### 核心代码 (infrastructure/)
- `infrastructure/storage/path_manager.py`
- `infrastructure/database/connection.py`
- `infrastructure/database/migrations.py`
- `infrastructure/database/repositories/*.py`

### 核心代码 (core/)
- `core/models/*.py` - 数据模型
- `core/crawler/weibo_api.py` - API客户端
- `core/parser/weibo_parser.py` - 数据解析器
- `core/downloader/media_downloader.py` - 下载器

### 服务层 (services/)
- `services/task_service.py`
- `services/weibo_service.py`
- `services/media_downloader_service.py`

### 参考代码
- `legacy/` - 旧版本代码,仅供参考,新代码不依赖它

---

## 🔄 Git提交历史

```bash
753efac - docs: 更新进度追踪文档,为下次AI开发会话做准备
c06e581 - chore: 清理项目结构和更新gitignore
3da92a2 - feat: 完成第二、三阶段 - 服务层和核心业务逻辑
0d09853 - feat: 完成第一阶段重构 - 基础设施和数据访问层
```

---

## ✅ 当前完成度

### 已完成 (100%)
- ✅ 基础设施层
- ✅ 数据模型层
- ✅ 数据访问层(Repository)
- ✅ 服务层
- ✅ 核心业务逻辑
- ✅ 文档完整

### 待完成
- ⏳ CLI层实现 (下一步任务)
- ⏳ 单元测试和集成测试
- ⏳ 收藏爬虫优化
- ⏳ 数据迁移脚本

---

*最后更新: 2026-01-04*
*当前版本: v2.0-beta*
*核心架构完成度: 100%*
