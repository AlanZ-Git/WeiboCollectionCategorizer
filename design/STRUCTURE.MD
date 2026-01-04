# WeiboCollectionCategorizer 模块架构设计

## 当前架构版本
- **版本**: v2.0 (重构中)
- **分支**: `rebuild_cc`
- **状态**: 核心架构重构完成

## 技术架构

### 整体架构图

```mermaid
graph TB
    A[CLI/main.py] --> B[Services服务层]
    B --> C1[TaskService]
    B --> C2[WeiboService]
    B --> C3[MediaDownloaderService]

    C1 --> D1[TaskRepository]
    C2 --> D2[WeiboRepository]
    C3 --> D3[MediaFileRepository]

    D1 --> E[DatabaseConnection/SQLite]
    D2 --> E
    D3 --> E

    C2 --> F[WeiboAPIClient]
    C2 --> G[WeiboParser]
    C3 --> H[MediaDownloader]

    F --> I[微博API]
    H --> J[PathManager]
```

### 分层架构说明

#### 1. CLI层 (cli/)
- **职责**: 命令行接口
- **文件**: `main.py`, `cli/commands.py`
- **功能**: 参数解析、命令路由

#### 2. 服务层 (services/)
- **职责**: 业务逻辑编排
- **核心服务**:
  - `TaskService` - 任务管理
  - `WeiboService` - 微博处理
  - `MediaDownloaderService` - 媒体下载
- **功能**: 协调Repository和核心业务逻辑

#### 3. 核心业务层 (core/)
- **爬虫模块** (`core/crawler/`):
  - `WeiboAPIClient` - API客户端
  - `FavoritesCrawler` - 收藏爬虫 (待实现)

- **解析模块** (`core/parser/`):
  - `WeiboParser` - 数据解析器

- **下载模块** (`core/downloader/`):
  - `MediaDownloader` - 媒体文件下载器

- **数据模型** (`core/models/`):
  - `Task` - 任务模型
  - `Weibo` - 微博模型
  - `MediaFile` - 媒体文件模型

#### 4. 数据访问层 (infrastructure/database/)
- **Repository模式**:
  - `TaskRepository` - 任务数据访问
  - `WeiboRepository` - 微博数据访问
  - `MediaFileRepository` - 媒体文件数据访问

- **连接管理**:
  - `DatabaseConnection` - 连接管理
  - `DatabaseMigration` - 数据库迁移

#### 5. 存储层 (infrastructure/storage/)
- **PathManager**: 统一路径管理
- **数据库**: SQLite (weibo.db)

## 项目目录结构

```
WeiboCollectionCategorizer/
├── main.py                          # CLI入口 (待重写)
├── config/
│   └── setting.json                 # 配置文件
├── core/                            # 核心业务逻辑
│   ├── models/                      # 数据模型
│   │   ├── task.py                  # 任务模型 ✅
│   │   ├── weibo.py                 # 微博模型 ✅
│   │   └── media_file.py            # 媒体模型 ✅
│   ├── crawler/                     # 爬虫模块
│   │   └── weibo_api.py             # API客户端 ✅
│   ├── parser/                      # 数据解析
│   │   └── weibo_parser.py          # 微博解析器 ✅
│   └── downloader/                  # 下载器
│       └── media_downloader.py      # 媒体下载器 ✅
├── infrastructure/                  # 基础设施层
│   ├── database/                    # 数据库
│   │   ├── connection.py            # 连接管理 ✅
│   │   ├── migrations.py            # 数据库迁移 ✅
│   │   └── repositories/            # 数据访问层
│   │       ├── task_repository.py   # 任务仓库 ✅
│   │       ├── weibo_repository.py  # 微博仓库 ✅
│   │       └── media_file_repository.py # 媒体仓库 ✅
│   └── storage/                     # 文件存储
│       └── path_manager.py          # 路径管理器 ✅
├── services/                        # 服务层
│   ├── task_service.py              # 任务服务 ✅
│   ├── weibo_service.py             # 微博服务 ✅
│   └── media_downloader_service.py  # 下载服务 ✅
├── cli/                             # 命令行界面
│   └── commands.py                  # CLI命令 (待实现)
├── utils/                           # 工具函数
│   └── logger.py                    # 日志工具 (待实现)
├── scripts/                         # 脚本
│   └── init_database.py             # 数据库初始化 ✅
├── tests/                           # 测试目录 (待实现)
├── legacy/                          # 旧代码 (已移入)
└── data/                            # 数据目录 (运行时生成)
    ├── weibo.db                     # SQLite数据库
    └── media/                       # 媒体文件
```

## 数据库设计

### 表结构

#### 1. tasks (任务队列表)
```sql
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    task_type TEXT NOT NULL DEFAULT 'single',
    status TEXT NOT NULL DEFAULT 'pending',
    priority INTEGER DEFAULT 0,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    error_message TEXT,
    notes TEXT,
    metadata TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);
```

#### 2. weibos (微博表)
```sql
CREATE TABLE weibos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    weibo_id INTEGER NOT NULL UNIQUE,
    bid TEXT NOT NULL,
    screen_name TEXT,
    text TEXT NOT NULL,
    article_url TEXT,
    topics TEXT,
    source_url TEXT NOT NULL UNIQUE,
    is_retweet INTEGER DEFAULT 0,
    retweet_id TEXT,
    retweet_text TEXT,
    retweet_screen_name TEXT,
    retweet_user_id INTEGER,
    retweet_source_url TEXT,
    publish_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    raw_data TEXT,
    download_status TEXT DEFAULT 'pending',
    category TEXT,                             -- 为LLM分类预留
    tags TEXT,                                 -- JSON数组
    notes TEXT
);
```

#### 3. media_files (媒体文件表)
```sql
CREATE TABLE media_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    weibo_id INTEGER NOT NULL,
    media_type TEXT NOT NULL,                  -- 'image' | 'video' | 'livephoto'
    original_url TEXT NOT NULL,
    local_path TEXT,
    file_size INTEGER,
    width INTEGER,
    height INTEGER,
    duration INTEGER,
    download_status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (weibo_id) REFERENCES weibos(weibo_id) ON DELETE CASCADE
);
```

## 数据流向

```mermaid
sequenceDiagram
    participant CLI as CLI
    participant Svc as Service层
    participant Repo as Repository
    participant DB as SQLite
    participant API as 微博API
    participant DL as Downloader

    CLI->>Svc: 添加任务
    Svc->>Repo: 保存任务
    Repo->>DB: INSERT

    CLI->>Svc: 处理任务
    Svc->>API: 获取微博数据
    API-->>Svc: 原始JSON

    Svc->>Svc: 解析数据
    Svc->>Repo: 保存微博
    Repo->>DB: INSERT

    Svc->>DL: 下载媒体
    DL->>DL: 保存文件
    DL-->>Svc: 本地路径

    Svc->>Repo: 更新状态
    Repo->>DB: UPDATE
```

## 设计优势

1. **分层架构**: CLI → Services → Core → Infrastructure,职责清晰
2. **Repository模式**: 数据访问层抽象,易于测试和扩展
3. **SQLite数据库**: 支持事务、索引、复杂查询,替代CSV
4. **独立模型**: 使用dataclass定义模型,类型安全
5. **媒体文件独立表**: 支持细粒度管理和下载状态追踪
6. **预留扩展**: category/tags字段为LLM分类预留
7. **旧代码保留**: 移至legacy目录供参考

## 开发进度

### ✅ 已完成
- [x] 基础设施层 (PathManager, DatabaseConnection)
- [x] 数据模型 (Task, Weibo, MediaFile)
- [x] Repository层 (所有仓库)
- [x] 服务层 (所有服务)
- [x] 核心业务逻辑 (API客户端、解析器、下载器)

### 🔄 进行中
- [ ] CLI层实现
- [ ] 集成测试

### ⏳ 待开始
- [ ] 收藏爬虫 (FavoritesCrawler)
- [ ] LLM分类集成
- [ ] PyQt6界面
- [ ] 数据迁移脚本

## 技术栈

- **语言**: Python 3.12+
- **数据库**: SQLite 3
- **HTTP**: requests
- **数据模型**: dataclasses
- **日志**: logging (待实现)
- **测试**: pytest (待实现)

---

*最后更新: 2026-01-04*
*重构分支: rebuild_cc*
*提交: 0d09853*
