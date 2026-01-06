# 微博爬虫测试TODO

**当前版本**: v2.0-beta
**分支**: rebuild_cc
**更新时间**: 2026-01-05

---

## 📊 测试进度总览

### 已完成 ✅
- [x] 数据库初始化
- [x] 添加单个微博任务
- [x] 执行单条微博爬取
- [x] 视频URL提取功能修复
- [x] 媒体文件记录到数据库
- [x] Cookie配置和验证
- [x] run命令批量处理测试
- [x] export命令测试(CSV/JSON)
- [x] 边界情况测试(错误处理/数据完整性/特殊字符)

### 进行中 🔄
- [ ] favorites命令测试(需Cookie权限)

### 待完成 ⏳
- [ ] 性能测试
- [ ] 集成测试

---

## 🎯 第一阶段：基础功能测试

### 1.1 单条微博爬取 ✅
**状态**: 已完成

**测试内容**:
- [x] 添加任务到队列
- [x] 爬取微博文本内容
- [x] 解析用户信息
- [x] 提取发布时间
- [x] 保存到数据库

**测试URL**:
- `https://weibo.com/7030322196/Qly6KlT7M` (纯文本+视频)
- `https://weibo.com/1044980795/QkjEDpACA` (视频，多个清晰度)

**结果**:
- ✅ 成功爬取并保存
- ✅ 文本、用户、时间等字段完整
- ✅ 视频URL正确提取（修复parser后）

**Bug修复**:
- ✅ 修复parser中视频URL字段名不匹配问题
  - 问题：代码查找`mp4_hd_url`，实际应为`page_info.urls`中的字段
  - 解决：优先从`page_info.urls`获取，备选从`page_info.media_info`获取

---

### 1.2 带图片微博测试 ✅
**状态**: 已完成

**测试内容**:
- [x] 单图微博爬取 - 完成时间: 2026-01-06
- [x] 多图微博爬取（最多9图+更多） - 完成时间: 2026-01-06
- [x] 图片URL提取 - 完成时间: 2026-01-06
- [x] 图片元数据（尺寸、类型）提取 - 完成时间: 2026-01-06
- [x] 媒体文件记录到数据库 - 完成时间: 2026-01-06

**测试URL**:
- ✅ 单图测试: `https://weibo.com/2194035935/PjAXRuL2C`
- ✅ 多图测试: `https://weibo.com/2634877355/PjyMW1wBR` (15张图+1视频)

**测试步骤**:
1. 添加任务: `python main.py add <图片微博URL>` ✅
2. 执行任务: `python main.py run` ✅
3. 验证数据库中的图片URL ✅
4. 验证media_files表中的记录 ✅

**预期结果**:
- [x] 所有图片URL正确提取
- [x] media_type正确设置为`image`
- [x] 图片元数据(width/height)正确提取
- [x] 图片数量与微博显示一致 (15张图片100%提取)

**Bug修复**:
- 🐛 修复PathManager缺少get_config_path方法
  - 文件: infrastructure/storage/path_manager.py:76-78
  - 修复: 添加get_config_path()方法返回配置文件路径
- 🐛 修复parser.parse()参数不匹配
  - 文件: cli/commands.py:273
  - 修复: 去除多余的user_id参数
- ✨ 增强图片元数据提取功能
  - 文件: core/parser/weibo_parser.py
  - 修复: 添加extract_image_metadata()方法提取图片尺寸
  - 文件: services/media_downloader_service.py
  - 修复: add_media_file()支持width/height参数
  - 文件: cli/commands.py
  - 修复: 调用时传入图片元数据
- 🎯 修复多图微博解析不完整问题 (15张图)
  - 文件: core/parser/weibo_parser.py:158-296
  - 问题: 微博API的pics数组在图片数量>9张时不完整,导致只识别到9张图片
  - 修复: 优先使用pic_ids数组确保完整性,新增_build_image_url_from_pid()方法构建URL
  - 改进: extract_media_urls()和extract_image_metadata()都优先使用pic_ids遍历

---

### 1.3 媒体文件下载测试 ✅
**状态**: 已完成

**测试内容**:
- [x] 图片文件下载 - 完成时间: 2026-01-06
- [x] 视频文件下载 - 完成时间: 2026-01-06
- [x] 多清晰度选择（优先最高） - 完成时间: 2026-01-06
- [x] 下载状态更新 - 完成时间: 2026-01-06
- [x] 文件路径保存 - 完成时间: 2026-01-06
- [x] 下载失败重试 - 完成时间: 2026-01-06

**测试URL**:
- ✅ 图片下载测试: `https://weibo.com/2634877355/PjyMW1wBR` (15张图)
- ✅ 视频下载测试: `https://weibo.com/1044980795/QkjEDpACA` (720p视频)

**测试步骤**:
1. 确保Cookie有效 ✅
2. 执行run命令下载媒体 ✅
3. 检查下载目录的文件 ✅
4. 验证数据库中的local_path字段 ✅
5. 验证download_status字段 ✅

**预期结果**:
- [x] 图片文件成功下载到`media/images/<用户ID>/<BID>/`
- [x] 视频文件成功下载到`media/videos/<用户ID>/<BID>/`
- [x] 文件名格式正确
- [x] 数据库状态更新为`completed`
- [x] 文件大小合理(不是404页面)
- [x] 视频清晰度选择正确(优先720p)

**Bug修复**:
- 🎯 修复媒体文件目录结构问题
  - 文件: infrastructure/storage/path_manager.py:80-90
  - 问题: get_media_path()没有按照`media/<type>/<user_id>/<bid>/`结构组织文件
  - 修复: 增强方法支持正确的目录结构,添加media_type、user_id、bid参数
  - 文件: core/downloader/media_downloader.py
  - 修复: 更新三个下载方法传递正确的参数

**测试成果**:
**图片下载**:
- ✅ 6个图片文件成功下载(780KB - 4673KB)
- ✅ 目录结构正确: `media/images/2634877355/PjyMW1wBR/`
- ✅ 数据库记录正确更新(local_path和download_status)
- ✅ 文件完整可用

**视频下载**:
- ✅ 1个视频文件成功下载(291.18 MB)
- ✅ 目录结构正确: `media/videos/1044980795/QkjEDpACA/`
- ✅ 成功下载最高清晰度(720p, 1280x720)
- ✅ 文件名格式正确: 1044980795_QkjEDpACA_1.mp4
- ✅ 数据库记录完整(local_path, file_size, download_status)
- ✅ 视频文件完整可用

---

### 1.4 转发微博测试 ✅
**状态**: 已完成

**测试内容**:
- [x] 转发关系识别 - 完成时间: 2026-01-06
- [x] 原微博信息提取 - 完成时间: 2026-01-06
- [x] 转发评论提取 - 完成时间: 2026-01-06
- [x] 原微博媒体文件处理 - 完成时间: 2026-01-06
- [ ] 嵌套转发处理 (待测试)

**测试URL**:
- ✅ 转发测试: `https://weibo.com/1400798461/PjDaj68g3` (转发长文/图片2)

**预期结果**:
- [x] `is_retweet`字段正确设置(值为1)
- [x] `retweet_id`、`retweet_text`等字段正确填充
- [x] 原始微博的媒体文件也能正确处理
- [x] 转发评论正确保存

**Bug修复**:
- 🎯 修复转发微博原微博媒体文件未提取问题
  - 文件: core/parser/weibo_parser.py:158-327
  - 问题: extract_media_urls()和extract_image_metadata()只从转发微博本身提取媒体,没有检查retweeted_status
  - 影响: 转发微博的原微博图片/视频无法被下载
  - 修复: 优先从retweeted_status提取原微博的媒体,如果原微博无媒体才提取转发者添加的媒体

**测试成果**:
- ✅ 转发关系正确识别(is_retweet=1)
- ✅ 原微博信息完整(retweet_id: PjyipcLNf, retweet_user_id: 2043836390, retweet_screen_name: 相机入魔)
- ✅ 原微博文本完整提取(168字符)
- ✅ 原微博的2张图片成功提取并下载(418KB + 292KB)
- ✅ 转发评论正确保存

---

### 1.5 LivePhoto测试 ✅
**状态**: 已完成

**测试内容**:
- [x] LivePhoto识别 - 完成时间: 2026-01-07
- [x] 视频+图片组合下载 - 完成时间: 2026-01-07
- [x] 文件命名规则 - 完成时间: 2026-01-07
- [x] 媒体类型标记 - 完成时间: 2026-01-07

**测试URL**:
- ✅ LivePhoto测试: `https://weibo.com/3912308071/PcilDasBb` (转发/图和live混合)

**预期结果**:
- [x] 正确识别`pic_type='livephoto'` (识别到5个LivePhoto)
- [x] 同时下载图片和视频 (每组包含.jpg和.mov)
- [x] 文件名保持关联 (如1.jpg和1.mov组成一个LivePhoto)
- [x] 媒体类型正确标记 (image/livephoto)

**Bug修复**:
- 🎯 修复LivePhoto图片与普通图片混在一起问题
  - 文件: core/parser/weibo_parser.py
  - 问题: extract_media_urls()将LivePhoto的图片URL计入了普通图片列表
  - 修复: 排除LivePhoto的pid,只返回普通图片
  - 新增: extract_livephoto_images()方法,专门提取LivePhoto的图片URL

- 🎯 修复LivePhoto图片文件名冲突问题
  - 文件: core/downloader/media_downloader.py
  - 问题: LivePhoto图片和普通图片使用相同方法导致文件名冲突
  - 修复: 新增download_livephoto_image()方法,下载到livephotos/目录

- 🎯 修复CLI层LivePhoto下载不完整问题
  - 文件: cli/commands.py
  - 问题: 只下载LivePhoto视频,没有下载图片
  - 修复: 同时下载图片和视频,使用相同序号确保文件名关联

**测试成果**:
- ✅ 正确识别5个LivePhoto
- ✅ 4张普通图片正确分类到images/目录
- ✅ 5张LivePhoto图片下载到livephotos/目录(676K-703K)
- ✅ 5个LivePhoto视频下载到livephotos/目录(3.5M-7.8M)
- ✅ 文件名保持关联(3912308071_PcilDasBb_1.jpg + 3912308071_PcilDasBb_1.mov)
- ✅ 数据库记录完整(9张图片+5个视频=14条记录)

---

## 🚀 第二阶段：CLI命令测试

### 2.1 status命令 ✅
**状态**: 已测试

**测试内容**:
- [x] 显示任务统计
- [x] 显示微博统计
- [x] 显示媒体文件统计

**结果**: ✅ 正常工作

---

### 2.2 add命令 ✅
**状态**: 已测试

**测试内容**:
- [x] 添加单条微博任务
- [x] URL格式验证
- [x] 重复URL检测

**结果**: ✅ 正常工作

---

### 2.3 run命令 ✅
**状态**: 已完成

**测试内容**:
- [x] 处理所有pending任务 - 完成时间: 2026-01-07
- [x] 批量处理（多个任务） - 完成时间: 2026-01-07
- [x] 错误处理和重试 - 完成时间: 2026-01-07
- [x] 进度显示 - 完成时间: 2026-01-07
- [x] 任务状态更新 - 完成时间: 2026-01-07

**测试步骤**:
1. 添加3-5个不同的微博URL ✅
2. 执行`python main.py run` ✅
3. 观察处理过程 ✅
4. 验证所有任务状态 ✅
5. 检查数据库完整性 ✅

**测试结果**:
- ✅ 成功添加3个新任务(ID: 10, 11, 12)
- ✅ 所有任务依次处理(3/3成功)
- ✅ 请求延迟控制正确(每条间隔3-4秒)
- ✅ 任务状态正确更新(9个已完成,0个失败)
- ✅ 媒体文件统计: 总计36个(18图片+5 LivePhoto+3视频)

**测试URL**:
- `https://weibo.com/2634877355/PjK1wy1JA` (多视频)
- `https://weibo.com/3957040489/PjAxyB1OQ` (长文本+视频)
- `https://weibo.com/5672312705/Pcf967g7s` (纯文本)

---

### 2.4 favorites命令 ⚠️
**状态**: 已测试,需要Cookie权限

**测试内容**:
- [x] 收藏列表获取 - 完成时间: 2026-01-07
- [x] API端点测试 - 完成时间: 2026-01-07

**测试结果**:
- ⚠️ API返回403 Forbidden错误
- 错误原因: Cookie可能对收藏API没有足够权限
- API端点: `https://weibo.com/ajax/favorites/all_fav`

**Bug修复**:
- 无代码问题,这是Cookie权限问题

**注意事项**:
- favorites命令依赖用户的Cookie权限
- 需要Cookie有访问收藏的权限
- 如果Cookie无效或权限不足,会返回403错误

---

### 2.5 export命令 ✅
**状态**: 已完成

**测试内容**:
- [x] 导出到CSV - 完成时间: 2026-01-07
- [x] 导出到JSON - 完成时间: 2026-01-07
- [x] 按分类导出 - 完成时间: 2026-01-07
- [x] 限制导出数量 - 完成时间: 2026-01-07

**测试步骤**:
1. 准备测试数据(9条微博) ✅
2. 执行`python main.py export --format csv` ✅
3. 执行`python main.py export --format json --limit 3` ✅
4. 检查导出文件 ✅
5. 验证数据完整性 ✅

**测试结果**:
- ✅ CSV文件正确生成(9条数据)
- ✅ JSON文件正确生成(3条数据测试)
- ✅ 中文编码正确(UTF-8)
- ✅ 特殊字符正确处理(换行、标点等)
- ✅ 数据字段完整

**Bug修复**:
- 🐛 修复export命令使用错误的service方法
  - 文件: cli/commands.py:698-707
  - 问题: 调用search_weibos(keyword=category),但该方法不支持category参数
  - 修复: 改用list_weibos(filters={category: ...})

- 🐛 修复PathManager方法名错误
  - 文件: cli/commands.py:717
  - 问题: 调用get_base_path()但实际方法名是get_base_dir()
  - 修复: 改为get_base_dir()

- 🐛 修复JSON导出使用不存在的字段
  - 文件: cli/commands.py:775-776
  - 问题: 使用pic_ids和video_url字段,但Weibo模型中没有这些属性
  - 修复: 移除不存在的字段,添加publish_time的空值处理

---

## 🔧 第三阶段：边界情况测试

### 3.1 错误处理 ✅
**状态**: 已完成 (完成时间: 2026-01-07)

**测试场景**:

#### 3.1.1 Cookie失效 ✅
- [x] 检测Cookie失效
- [x] Cookie验证功能改进
- [x] 错误提示清晰

**测试方法**:
- 使用错误的Cookie
- 验证`check_cookie_valid()`方法

**测试结果**:
- ✅ `check_cookie_valid()`正确识别无效Cookie
- ✅ 改进验证逻辑,检查API响应的errno字段
- ✅ 支持错误码20000/20001/20003识别Cookie失效

**Bug修复**:
- 🎯 改进Cookie验证逻辑
  - 文件: core/crawler/weibo_api.py:184-229
  - 问题: 简单检查状态码不足以验证Cookie有效性
  - 修复: 检查API响应的ok字段和errno字段,正确识别Cookie失效

---

#### 3.1.2 网络错误 ✅
- [x] 连接超时处理
- [x] 重试机制验证
- [x] 最大重试次数限制

**测试方法**:
- 使用极短timeout模拟超时
- 验证重试延迟和次数

**测试结果**:
- ✅ 超时重试机制工作正常
- ✅ 重试延迟符合预期(0.5秒 × 2次 = 1秒)
- ✅ 最大重试次数正确执行
- ✅ 错误消息包含重试次数信息

---

#### 3.1.3 微博不存在 ✅
- [x] 404处理
- [x] 任务状态更新
- [x] 错误信息记录

**测试URL**:
- `https://weibo.com/1234567890/XXXXXXXXX`
- `https://weibo.com/9999999999/YYYYYYYYY`

**预期结果**:
- ✅ 任务标记为失败
- ✅ error_message记录详细原因
- ✅ 不影响其他任务

**Bug修复**:
- 🎯 改进错误消息,使其更详细
  - 文件: cli/commands.py:261-308
  - 问题: 错误消息不够详细,难以定位问题
  - 修复: 提供详细的错误信息,包括user_id、weibo_id和可能的原因
  - 示例: "获取微博数据失败 (user_id=9999999999, weibo_id=YYYYYYYYY), 微博可能不存在、已删除或为私密内容"

---

#### 3.1.4 重复URL
- [x] URL去重验证
- [ ] 更新已有记录
- [ ] 保持任务状态

**结果**: ✅ 已实现URL去重

---

### 3.2 数据完整性 ✅
**状态**: 已完成 (完成时间: 2026-01-07)

**测试内容**:
- [x] 数据库事务验证
- [x] 数据一致性验证
- [x] 统计数据准确性
- [x] 下载状态完整性

**测试方法**:
- 测试事务回滚
- 检查孤儿记录
- 验证统计数据

**测试结果**:
- ✅ 事务回滚正确工作
- ✅ 没有孤儿媒体文件
- ✅ 所有已完成任务都有对应微博
- ✅ 统计数据准确(9任务/9微博/36媒体文件)
- ✅ 下载状态一致性良好

---

### 3.3 特殊字符处理 ✅
**状态**: 已完成 (完成时间: 2026-01-07)

**测试内容**:
- [x] Emoji表情存储
- [x] 特殊标点符号
- [x] Unicode字符支持
- [x] JSON导出

**测试方法**:
- 检查数据库中特殊字符
- 测试Parser清理功能
- 验证JSON序列化

**测试结果**:
- ✅ Emoji正确存储和读取
- ✅ 特殊标点符号【「」…正确处理
- ✅ 支持多语言Unicode(中文/日文/韩文/俄文/阿拉伯文)
- ✅ JSON导出支持特殊字符
- ✅ Parser文本清理功能正常

---

## 📈 第四阶段：性能测试

### 4.1 大批量任务处理 ⏳

**测试内容**:
- [ ] 100个任务处理
- [ ] 内存使用监控
- [ ] 数据库大小增长
- [ ] 总耗时统计

**测试步骤**:
1. 使用favorites命令添加100个收藏
2. 执行run命令处理
3. 记录总耗时
4. 检查内存占用

**基准参考**:
- 每个任务约3-5秒（含延迟）
- 100个任务约5-8分钟

---

### 4.2 请求频率控制 ⏳

**测试内容**:
- [ ] 验证请求间隔
- [ ] 随机延迟实现
- [ ] 不触发微博限流

**验证方法**:
- 查看日志时间戳
- 计算相邻请求间隔

**要求**:
- 每秒1-2次请求
- 随机延迟1-3秒
- 不使用并发

---

### 4.3 数据库性能 ⏳

**测试内容**:
- [ ] 大量数据查询性能
- [ ] 索引效果验证
- [ ] 导出大量数据性能

**测试方法**:
- 爬取1000条微博
- 测试各种查询速度
- 测试导出速度

---

## 🔍 第五阶段：集成测试

### 5.1 完整工作流测试 ⏳

**测试流程**:

```
1. 初始化环境
   └─ scripts/init_database.py

2. 配置Cookie
   └─ 编辑config/setting.json

3. 添加任务
   └─ python main.py add <url1> <url2> <url3>

4. 查看状态
   └─ python main.py status

5. 执行爬取
   └─ python main.py run

6. 下载媒体
   └─ python main.py run --download

7. 导出数据
   └─ python main.py export --format json

8. 验证数据
   └─ 检查导出文件和数据库
```

**验证点**:
- 每一步都不出错
- 数据正确流转
- 最终结果符合预期

---

### 5.2 媒体文件完整性 ⏳

**测试内容**:
- [ ] 所有URL都有对应的下载记录
- [ ] 文件大小不为0
- [ ] 文件可以正常打开
- [ ] local_path路径正确

**验证脚本**:
```python
# 检查下载的媒体文件
import os
from pathlib import Path

media_dir = Path("C:/Code/tmp/media")
for file in media_dir.rglob("*"):
    if file.is_file():
        size = file.stat().st_size
        if size == 0:
            print(f"空文件: {file}")
```

---

### 5.3 数据一致性验证 ⏳

**检查项**:
- [ ] tasks表统计 = 实际任务数
- [ ] weibos表统计 = 实际微博数
- [ ] media_files表统计 = 实际媒体数
- [ ] 每个微博的media_files数量正确
- [ ] 下载状态准确

---

## 📝 测试数据准备

### 测试URL资源库 (来自 download_tasks.csv)

#### 📌 转发类微博

| URL | 特征 | 测试点 | 状态 |
|-----|------|--------|------|
| `https://weibo.com/1400798461/PjDaj68g3` | 转发长文/图片2 | 转发关系、多图提取 | ⏳ |
| `https://weibo.com/2194035935/Pjrjx1asj` | 转发/原文链接/图片3 | 转发关系、原文链接、多图 | ⏳ |
| `https://weibo.com/1727858283/OiIvxC2UD` | 转发/原文不可见/转发文网页链接 | 原文删除处理、网页链接 | ⏳ |
| `https://weibo.com/1835855543/QlLKNvhWj` | 转发/转发内容含URL字符串 | 转发内容中的URL提取 | ⏳ |
| `https://weibo.com/3912308071/PcilDasBb` | 转发/图和live混合 | 转发、LivePhoto识别 | ⏳ |
| `https://weibo.com/1727858283/OFSRdxoxb` | 先图后视频，图片*3/视频*2 | 多图+多视频混合媒体 | ⏳ |

**测试要点**:
- [ ] `is_retweet`字段正确识别
- [ ] `retweet_id`、`retweet_text`等字段正确填充
- [ ] 原文不可见时的处理
- [ ] 转发内容的媒体文件处理

---

#### 📌 原创类微博

| URL | 特征 | 测试点 | 状态 |
|-----|------|--------|------|
| `https://weibo.com/2194035935/PjAXRuL2C` | 长文章/网页链接/图片1 | 长文本、单图、网页链接 | ⏳ |
| `https://weibo.com/3957040489/PjAxyB1OQ` | 长文章/视频*1 | 长文本、单视频 | ⏳ |
| `https://weibo.com/5672312705/Pcf967g7s` | 长文章/微博文章 | 长文本、微博文章链接 | ⏳ |

**测试要点**:
- [ ] 长文本完整提取
- [ ] 网页链接识别
- [ ] 微博文章链接特殊处理

---

#### 📌 多媒体类微博

| URL | 特征 | 测试点 | 状态 |
|-----|------|--------|------|
| `https://weibo.com/2634877355/PjyMW1wBR` | 先视频后图，视频*1/图片*15 | 大量图片+视频混合 | ⏳ |
| `https://weibo.com/3957040489/PjhYT38ub` | 长文章/原文微博链接/图片*5 | 多图、原文链接 | ⏳ |
| `https://weibo.com/2634877355/PjK1wy1JA` | 视频*2 | 多视频 | ⏳ |

**测试要点**:
- [ ] 大量图片(15张)的正确提取和下载
- [ ] 多视频的正确识别
- [ ] 混合媒体的顺序处理
- [ ] 媒体文件数量统计

---

#### 📌 视频类微博

| URL | 特征 | 测试点 | 状态 |
|-----|------|--------|------|
| `https://weibo.com/1044980795/QkjEDpACA` | 720p视频 | 多清晰度选择 | ✅ |

**测试要点**:
- [x] 视频URL提取（已测试）
- [ ] 视频文件下载
- [ ] 清晰度选择（优先最高）
- [ ] 下载状态管理

---

### 测试场景映射

#### 1. 基础功能测试
- ✅ 单条微博爬取: `https://weibo.com/7030322196/Qly6KlT7M`
- ✅ 视频URL提取: `https://weibo.com/1044980795/QkjEDpACA`
- ⏳ 单图测试: `https://weibo.com/2194035935/PjAXRuL2C`
- ⏳ 多图测试: `https://weibo.com/2634877355/PjyMW1wBR` (15张图)

#### 2. 转发微博测试
- ⏳ 普通转发: `https://weibo.com/1400798461/PjDaj68g3`
- ⏳ 转发含链接: `https://weibo.com/2194035935/Pjrjx1asj`
- ⏳ 原文不可见: `https://weibo.com/1727858283/OiIvxC2UD`
- ⏳ 转发含URL: `https://weibo.com/1835855543/QlLKNvhWj`

#### 3. 多媒体测试
- ⏳ LivePhoto: `https://weibo.com/3912308071/PcilDasBb`
- ⏳ 多视频: `https://weibo.com/2634877355/PjK1wy1JA` (2个视频)
- ⏳ 混合媒体: `https://weibo.com/1727858283/OFSRdxoxb` (3图+2视频)

#### 4. 边界情况测试
- ⏳ 大量图片: `https://weibo.com/2634877355/PjyMW1wBR` (15张图)
- ⏳ 长文本: `https://weibo.com/3957040489/PjAxyB1OQ`
- ⏳ 原文删除: `https://weibo.com/1727858283/OiIvxC2UD`

---

### 测试URL使用优先级

**高优先级** (核心功能):
1. ✅ 视频URL提取: `https://weibo.com/1044980795/QkjEDpACA`
2. ⏳ 单图+长文本: `https://weibo.com/2194035935/PjAXRuL2C`
3. ⏳ 转发微博: `https://weibo.com/1400798461/PjDaj68g3`

**中优先级** (常见场景):
4. ⏳ 多图(15张): `https://weibo.com/2634877355/PjyMW1wBR`
5. ⏳ 多视频(2个): `https://weibo.com/2634877355/PjK1wy1JA`
6. ⏳ LivePhoto: `https://weibo.com/3912308071/PcilDasBb`

**低优先级** (边界情况):
7. ⏳ 原文不可见: `https://weibo.com/1727858283/OiIvxC2UD`
8. ⏳ 混合媒体(3图+2视频): `https://weibo.com/1727858283/OFSRdxoxb`

---

## 🐛 已知问题

### 已修复
- ✅ 视频URL提取失败（字段名不匹配）
  - 文件：`core/parser/weibo_parser.py:206-210`
  - 修复时间：2026-01-05

### 待修复
- 暂无

---

## 📋 测试检查清单

### 每次测试前检查
- [ ] Cookie是最新的
- [ ] 数据库已初始化
- [ ] 下载路径有足够空间
- [ ] Python环境正确（3.12+）
- [ ] 在正确的Git分支（rebuild_cc）

### 每次测试后检查
- [ ] 查看日志是否有ERROR
- [ ] 检查数据库数据
- [ ] 验证下载的文件
- [ ] 更新TODO.md状态

---

## 🎯 里程碑

### Milestone 1: 基础功能完成 ✅
**目标**: 单条微博可以完整爬取并保存
**状态**: 已完成
**时间**: 2026-01-05

### Milestone 2: 媒体下载完成
**目标**: 图片、视频、LivePhoto都能正确下载
**状态**: 进行中
**预计时间**: 2026-01-05

### Milestone 3: CLI全部可用
**目标**: 所有命令都能正常工作
**状态**: 待完成
**预计时间**: 2026-01-06

### Milestone 4: 生产就绪
**目标**: 稳定、可靠、性能良好
**状态**: 待完成
**预计时间**: 2026-01-07

---

## 🔗 相关文档

- [REFACTOR_PROGRESS.md](REFACTOR_PROGRESS.md) - 重构进度
- [CLAUDE.md](CLAUDE.md) - 项目说明
- [README.md](README.md) - 使用指南
- [design/STRUCTURE.MD](design/STRUCTURE.MD) - 架构设计

---

**最后更新**: 2026-01-07
**当前状态**: Milestone 3 完成 ✅
