# 微博爬虫开发任务清单

**当前版本**: v2.0-beta
**分支**: rebuild_cc
**更新时间**: 2026-01-07

---

## ✅ 已完成功能

### 核心架构 (100%)
- [x] 分层架构设计 (CLI → Services → Core → Repositories → Database)
- [x] SQLite数据库设计 (tasks/weibos/media_files三张表)
- [x] 数据模型层 (Task/Weibo/MediaFile)
- [x] Repository模式数据访问层
- [x] 服务层业务逻辑编排

### 功能模块 (100%)
- [x] 微博API客户端 (单条微博/收藏列表)
- [x] 数据解析器 (文本/媒体/转发/话题)
- [x] 媒体下载器 (图片/视频/LivePhoto)
- [x] 任务队列管理 (添加/处理/重试)
- [x] Cookie验证和错误处理

### CLI层 (100%)
- [x] add命令 - 添加微博任务
- [x] run命令 - 批量处理任务
- [x] favorites命令 - 爬取收藏列表
- [x] status命令 - 查看状态统计
- [x] export命令 - 导出CSV/JSON

### 测试验证 (100%)
- [x] 单条微博爬取 (文本/图片/视频)
- [x] 多图微博 (15张图片)
- [x] 转发微博 (原创微博识别)
- [x] LivePhoto (图片+视频组合)
- [x] 媒体文件下载 (自动分类和状态管理)
- [x] 边界情况 (Cookie失效/网络错误/微博不存在)
- [x] 集成测试 (完整工作流)
- [x] 数据导出 (CSV/JSON)

---

## ⏳ 待开发功能

### 1. LLM自动分类 (下一阶段)

**目标**: 使用大语言模型自动为微博分类和打标签

#### 1.1 选择LLM服务
- [ ] 评估LLM方案 (OpenAI/Claude/本地模型)
- [ ] 成本预算和API密钥配置
- [ ] 测试API调用效果

#### 1.2 分类功能
- [ ] 设计分类提示词(Prompt)
- [ ] 实现分类服务 (services/classification_service.py)
- [ ] 集成到run命令 (爬取后自动分类)
- [ ] 支持手动重新分类

#### 1.3 标签生成
- [ ] 设计标签提取提示词
- [ ] 实现标签提取功能
- [ ] 标签去重和合并

### 2. 收藏爬虫增强

**目标**: 优化收藏列表获取,支持增量更新

- [ ] 优化API请求频率和分页逻辑
- [ ] 增量更新机制 (只获取新收藏)
- [ ] 收藏夹分类支持
- [ ] 收藏时间记录

### 3. 数据迁移工具

**目标**: 从旧版CSV数据迁移到SQLite

- [ ] 编写CSV数据读取脚本
- [ ] 数据格式转换和清洗
- [ ] 批量导入到数据库
- [ ] 数据完整性验证

### 4. 单元测试

**目标**: 为核心模块编写单元测试

- [ ] Repository层测试 (mock数据库)
- [ ] Service层测试 (mock依赖)
- [ ] Parser测试 (测试数据集)
- [ ] API Client测试 (mock HTTP响应)

### 5. UI界面 (长期规划)

**目标**: 提供图形界面管理微博收藏

- [ ] 评估PyQt6集成方案
- [ ] 设计界面布局
- [ ] 实现数据浏览功能
- [ ] 实现分类和标签管理
- [ ] 实现搜索和过滤

---

## 📝 技术债务

### 代码质量
- [ ] 添加类型注解 (Type Hints)
- [ ] 完善文档字符串 (Docstrings)
- [ ] 统一日志格式
- [ ] 异常处理优化

### 性能优化 (暂不优先)
- [ ] 批量数据库操作优化
- [ ] 媒体下载并发控制
- [ ] 数据库查询索引优化
- [ ] 大量数据导出性能测试

### 安全性
- [ ] Cookie加密存储
- [ ] 敏感信息环境变量管理
- [ ] 请求频率保护机制

---

## 🚀 快速开始

### 初始化项目
```bash
# 1. 克隆项目
git clone <repository>
cd WeiboCollectionCategorizer

# 2. 切换到开发分支
git checkout rebuild_cc

# 3. 初始化数据库
export PYTHONIOENCODING=utf-8
C:/ProgramData/anaconda3/envs/current/python.exe scripts/init_database.py

# 4. 配置Cookie
# 编辑 config/setting.json, 添加你的微博Cookie
```

### 使用CLI
```bash
# 添加单条微博
python main.py add <微博URL>

# 爬取收藏
python main.py favorites --max-pages 5

# 处理任务
python main.py run

# 查看状态
python main.py status

# 导出数据
python main.py export --format csv --output data.csv
```

---

## 🔗 相关文档

- [README.md](README.md) - 项目说明和使用指南
- [REFACTOR_PROGRESS.md](REFACTOR_PROGRESS.md) - 重构进度追踪
- [CLAUDE.md](CLAUDE.md) - AI开发指导文档
- [design/STRUCTURE.MD](design/STRUCTURE.MD) - 架构设计文档

---

## 📊 项目统计

### 代码规模
- 核心模块: 15+ 个文件
- 总代码行数: ~5000+ 行
- 测试覆盖: 集成测试完成

### Git提交历史
```
897a1e8 - docs: 添加最终测试报告
78bd8fc - docs: 更新TODO.md记录第五阶段集成测试完成
2741795 - test: 添加第五阶段集成测试
f4baa29 - test: 完成第三阶段边界情况测试
7f081dd - test: CLI命令测试完成并修复export命令bug
```

---

## 🎯 里程碑

### ✅ Milestone 1: 核心架构完成
**完成时间**: 2026-01-04
**状态**: 已完成

### ✅ Milestone 2: CLI层完成
**完成时间**: 2026-01-04
**状态**: 已完成

### ✅ Milestone 3: 媒体下载完成
**完成时间**: 2026-01-06
**状态**: 已完成

### ✅ Milestone 4: 测试验证完成
**完成时间**: 2026-01-07
**状态**: 已完成

### ⏳ Milestone 5: LLM分类 (下一阶段)
**状态**: 待开始
**预计**: 2026-01-XX

---

**最后更新**: 2026-01-07
**当前版本**: v2.0-beta
**开发分支**: rebuild_cc
**核心完成度**: 100% ✅
**测试完成度**: 100% ✅
