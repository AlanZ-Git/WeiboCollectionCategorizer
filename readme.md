# 微博收藏分类器 WeiboCollectionCategorizer v2.0

## 项目简介

WeiboCollectionCategorizer 是一个智能化的微博收藏管理工具,正在进行v2.0重构,采用SQLite数据库和清晰分层架构。

### 核心功能 (已完成)
- ✅ **智能采集**: 从微博收藏列表或单条链接获取完整内容
- ✅ **数据存储**: 使用SQLite数据库存储微博文字、媒体文件及元数据
- ✅ **媒体下载**: 支持图片、视频、LivePhoto下载
- ✅ **去重机制**: 基于source_url自动去重
- ⏳ **LLM分类**: 预留category和tags字段 (待集成)
- ⏳ **可视化管理**: 计划支持PyQt6界面 (下一阶段)

### 使用场景
解决微博收藏数量庞大无法有效管理的问题,实现个人知识库的建立和维护。

---

## 重构进度 (v2.0)

### 当前分支: `rebuild_cc`

### ✅ 已完成 (第一阶段 & 第二阶段 & 第三阶段核心)

#### 1. 基础设施层
- [x] PathManager - 统一路径管理
- [x] DatabaseConnection - 数据库连接和事务管理
- [x] 数据库表结构 (tasks/weibos/media_files)

#### 2. 数据模型层
- [x] Task模型 - 任务数据模型
- [x] Weibo模型 - 微博数据模型
- [x] MediaFile模型 - 媒体文件模型

#### 3. 数据访问层 (Repository模式)
- [x] TaskRepository - 任务CRUD和查询
- [x] WeiboRepository - 微博CRUD和搜索
- [x] MediaFileRepository - 媒体文件管理

#### 4. 服务层
- [x] TaskService - 任务管理服务
- [x] WeiboService - 微博处理服务
- [x] MediaDownloaderService - 媒体下载服务

#### 5. 核心业务逻辑
- [x] WeiboAPIClient - 微博API客户端 (支持收藏和单条微博)
- [x] WeiboParser - 数据解析器 (支持文本、媒体提取)
- [x] MediaDownloader - 媒体文件下载器 (图片/视频/LivePhoto)

### 🔄 进行中

#### 6. CLI层
- [ ] 重写main.py - 命令行接口
- [ ] 实现子命令 (add/run/favorites/export)

#### 7. 测试
- [ ] 单元测试
- [ ] 集成测试 (需要用户提供cookie)

### ⏳ 下一阶段计划

#### 8. 收藏爬虫增强
- [ ] FavoritesCrawler - 优化收藏列表获取
- [ ] 增量更新机制

#### 9. 数据迁移
- [ ] LegacyDataMigrator - 从CSV迁移到SQLite
- [ ] 数据验证和完整性检查

#### 10. LLM集成 (第四阶段)
- [ ] 接入LLM API
- [ ] 自动分类和标签生成
- [ ] 分类规则管理

#### 11. UI集成 (第五阶段)
- [ ] 评估现有UI项目
- [ ] PyQt6界面集成
- [ ] 数据可视化管理

---

## 技术架构

### 分层架构

```
CLI层 (main.py)
    ↓
服务层 (Services)
    ↓
核心业务层 (Core) ← 数据访问层 (Repositories)
    ↓                      ↓
微博API              数据库 (SQLite)
```

### 核心模块

| 层级 | 模块 | 状态 | 说明 |
|------|------|------|------|
| CLI | main.py | 🔄 | 命令行入口,待重写 |
| Services | TaskService | ✅ | 任务管理 |
| Services | WeiboService | ✅ | 微博处理 |
| Services | MediaDownloaderService | ✅ | 媒体下载 |
| Core | WeiboAPIClient | ✅ | API客户端 |
| Core | WeiboParser | ✅ | 数据解析 |
| Core | MediaDownloader | ✅ | 文件下载 |
| Models | Task/Weibo/MediaFile | ✅ | 数据模型 |
| Repositories | TaskRepository | ✅ | 任务数据访问 |
| Repositories | WeiboRepository | ✅ | 微博数据访问 |
| Repositories | MediaFileRepository | ✅ | 媒体数据访问 |
| Infrastructure | DatabaseConnection | ✅ | 连接管理 |
| Infrastructure | PathManager | ✅ | 路径管理 |

### 数据库设计

#### 表结构
- **tasks**: 任务队列表 (支持单条微博和收藏爬取)
- **weibos**: 微博数据表 (含分类和标签字段)
- **media_files**: 媒体文件表 (图片/视频/LivePhoto分别管理)

详细设计见: [design/STRUCTURE.MD](design/STRUCTURE.MD)

---

## 快速开始

### 环境要求
- Python 3.12+
- 依赖包: requests (其他待添加到requirements.txt)

### 安装
```bash
git clone <repository>
cd WeiboCollectionCategorizer
git checkout rebuild_cc
```

### 初始化数据库
```bash
python scripts/init_database.py
```

### 配置Cookie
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

## 开发说明

### 开发模式
本项目主要由Claude Code (Claude Sonnet 4.5) 协助开发,采用AI辅助编程模式。

### 开发策略
- **分支开发**: rebuild_cc分支进行重构,main分支保持稳定
- **分阶段实施**: 每个阶段独立测试通过
- **代码保留**: 旧代码移至legacy/目录供参考
- **文档同步**: 更新design/STRUCTURE.MD和REFACTOR_PROGRESS.md

### 项目结构
```
WeiboCollectionCategorizer/
├── core/              # 核心业务逻辑 ✅
├── infrastructure/    # 基础设施层 ✅
├── services/          # 服务层 ✅
├── cli/              # 命令行界面 🔄
├── legacy/           # 旧代码 (v1.0)
├── scripts/          # 工具脚本 ✅
└── tests/            # 测试 ⏳
```

---

## 使用示例

### 添加单条微博任务 (待实现)
```bash
python main.py add "https://weibo.com/123/abc"
```

### 批量处理任务 (待实现)
```bash
python main.py run --ignore-status --overwrite-media
```

### 爬取收藏 (待实现)
```bash
python main.py favorites --max-pages 10 --add-to-tasks
```

---

## 参考资料

- [重构进度追踪](REFACTOR_PROGRESS.md)
- [架构设计文档](design/STRUCTURE.MD)
- [参考项目](reference/weibo-crawler)

---

## 开发声明

本项目主要使用Claude Code (Claude Sonnet 4.5) 协助开发,负责需求分析、架构设计、代码实现和测试调试。

## 许可证

待确定

---

*最后更新: 2026-01-04*
*当前版本: v2.0-beta*
*重构分支: rebuild_cc*