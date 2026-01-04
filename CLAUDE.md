# CLAUDE.md

本文件为Claude Code (claude.ai/code) 在此代码仓库中工作时提供指导。

## 项目概述

WeiboCollectionCategorizer 是一个Python工具，用于爬取微博收藏、下载带媒体的帖子，并使用LLM对其进行分类。该项目可以批量处理收藏的微博帖子，用于个人存档和整理。

## 常用命令

### 安装设置
```bash
# 安装依赖 (基于参考的weibo-crawler)
pip install lxml pymongo PyMySQL requests schedule tqdm
```

### 运行应用程序
```bash
# 使用默认设置运行主爬虫
python main.py

# 获取收藏 (默认最多5页)
python main.py --favorites

# 获取自定义页数限制的收藏并添加到下载任务
python main.py --favorites --max-pages 10 --add-to-tasks

# 使用状态覆盖和媒体覆写选项运行
python main.py --ignore-status --overwrite-pics --overwrite-videos
```

## 架构

### 核心模块
- **main.py**: 入口点，包含CLI参数和协调逻辑
- **config.py**: 配置管理和cookie处理
- **weibo_api.py**: 微博API交互和数据获取
- **weibo_parser.py**: 将微博JSON响应解析为结构化数据
- **data_storage.py**: CSV数据持久化
- **task_manager.py**: 下载任务队列管理
- **media_downloader.py**: 图片/视频下载处理
- **path_manager.py**: 文件路径和目录管理
- **favorites_crawler.py**: 爬取收藏的特定逻辑
- **logger.py**: 集中式日志设置

### 数据流
1. **Cookie设置**: 通过`get_cookie.py`交互式获取cookie
2. **任务创建**: 通过`task_manager.py`将URL添加到CSV任务队列
3. **数据获取**: 通过`weibo_api.py`使用提取的user_id/weibo_id进行API调用
4. **解析**: 通过`weibo_parser.py`处理JSON响应
5. **媒体下载**: 图片/视频下载到`media/`目录
6. **存储**: 结构化数据保存到`weibo/`目录中的CSV文件

### 关键数据结构
- 任务以CSV格式存储，包含状态跟踪 (pending/completed/failed)
- 微博数据包括文本内容、媒体URL、用户信息和转发链
- 媒体文件按user_id和weibo_id命名约定组织

### 配置
- **setting.json**: 包含用户cookie和下载路径
- 访问私人收藏需要cookie认证
- 下载路径通过`path_manager.py`管理

### 参考集成
项目包含`reference/weibo-crawler`作为子模块，用于参考已建立的微博爬取模式和API使用方法。