"""
CLI命令处理器
提供所有命令行接口的实现
"""
import logging

# 确保root logger也有配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

from typing import Optional
from pathlib import Path

from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.repositories.task_repository import TaskRepository
from infrastructure.database.repositories.weibo_repository import WeiboRepository
from infrastructure.database.repositories.media_file_repository import MediaFileRepository
from services.task_service import TaskService
from services.weibo_service import WeiboService
from services.media_downloader_service import MediaDownloaderService
from core.crawler.weibo_api import WeiboAPIClient
from core.parser.weibo_parser import WeiboParser
from core.downloader.media_downloader import MediaDownloader, DownloadConfig
from core.models.task import TaskType, TaskStatus
from core.models.media_file import MediaType, DownloadStatus

logger = logging.getLogger(__name__)


class CLIContext:
    """CLI上下文管理器,管理所有服务实例"""

    def __init__(self, config_path: str = None):
        """
        初始化CLI上下文

        Args:
            config_path: 配置文件路径
        """
        # 初始化路径管理器
        self.path_manager = PathManager(config_path)

        # 初始化数据库连接
        self.db = DatabaseConnection(str(self.path_manager.get_db_path()))

        # 初始化repositories
        self.task_repo = TaskRepository(self.db)
        self.weibo_repo = WeiboRepository(self.db)
        self.media_repo = MediaFileRepository(self.db)

        # 初始化services
        self.task_service = TaskService(self.task_repo)
        self.weibo_service = WeiboService(self.weibo_repo)

        # API客户端和解析器(延迟初始化,需要cookie)
        self._api_client = None
        self._parser = None

    def get_api_client(self, cookie: str) -> WeiboAPIClient:
        """获取API客户端实例"""
        if self._api_client is None:
            self._api_client = WeiboAPIClient(cookie=cookie)
        return self._api_client

    def get_parser(self) -> WeiboParser:
        """获取解析器实例"""
        if self._parser is None:
            self._parser = WeiboParser()
        return self._parser

    def get_downloader(self, config: DownloadConfig = None, cookie: str = None) -> MediaDownloader:
        """获取下载器实例"""
        if config is None:
            config = DownloadConfig()
        # 如果提供了cookie,更新配置
        if cookie:
            config.cookie = cookie
        return MediaDownloader(self.path_manager, config)

    def load_cookie(self) -> str:
        """从配置文件加载cookie"""
        import json
        config_file = self.path_manager.get_config_path()

        if not config_file.exists():
            raise FileNotFoundError(
                f"配置文件不存在: {config_file}\n"
                "请先运行初始化命令创建配置文件"
            )

        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        cookie = config.get('cookie', '').strip()
        if not cookie:
            raise ValueError(
                "配置文件中未找到cookie\n"
                "请在config/setting.json中设置你的微博Cookie"
            )

        return cookie

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # 清理资源
        # DatabaseConnection使用上下文管理器,无需手动close
        pass


class AddCommand:
    """添加任务命令"""

    def __init__(self, context: CLIContext):
        self.context = context

    def execute(self, url: str, task_type: str = 'single', notes: str = None):
        """
        执行添加任务命令

        Args:
            url: 微博URL
            task_type: 任务类型 (single/favorites)
            notes: 任务备注
        """
        try:
            # 解析任务类型
            if task_type == 'favorites':
                task_type_enum = TaskType.FAVORITES
            else:
                task_type_enum = TaskType.SINGLE

            # 添加任务
            task = self.context.task_service.add_task(
                url=url,
                task_type=task_type_enum,
                notes=notes
            )

            logger.info(f"✓ 任务添加成功 (ID: {task.id})")
            logger.info(f"  URL: {task.url}")
            logger.info(f"  类型: {task.task_type.value}")
            if task.notes:
                logger.info(f"  备注: {task.notes}")

        except ValueError as e:
            logger.error(f"✗ 添加失败: {e}")
            return False
        except Exception as e:
            logger.error(f"✗ 添加任务时发生错误: {e}")
            return False

        return True


class RunCommand:
    """运行任务命令"""

    def __init__(self, context: CLIContext):
        self.context = context

    def execute(self,
                ignore_status: bool = False,
                overwrite_media: bool = False,
                batch_size: int = 10,
                delay: float = 2.0):
        """
        执行运行任务命令

        Args:
            ignore_status: 是否忽略任务状态(处理所有任务)
            overwrite_media: 是否覆盖已下载的媒体文件
            batch_size: 批次大小
            delay: 请求延迟(秒)
        """
        try:
            # 加载cookie
            cookie = self.context.load_cookie()
            api_client = self.context.get_api_client(cookie)
            parser = self.context.get_parser()

            # 获取待处理任务
            if ignore_status:
                # 获取所有未完成的任务
                tasks = self.context.task_service.get_all_tasks(
                    status=TaskStatus.COMPLETED,
                    limit=None
                )
                # 反向:获取非completed的任务
                all_tasks = self.context.task_service.get_all_tasks()
                tasks = [t for t in all_tasks if t.status != TaskStatus.COMPLETED]
            else:
                tasks = self.context.task_service.get_pending_tasks()

            if not tasks:
                logger.info("没有待处理的任务")
                return True

            logger.info(f"找到 {len(tasks)} 个待处理任务")

            # 处理任务
            success_count = 0
            failed_count = 0

            for i, task in enumerate(tasks, 1):
                logger.info(f"\n[{i}/{len(tasks)}] 处理任务: {task.url}")

                try:
                    # 标记为处理中
                    self.context.task_service.mark_task_processing(task.id)

                    # 添加延迟(模拟人类操作)
                    if i > 1:
                        import time
                        time.sleep(delay)

                    # 处理任务
                    if self._process_single_task(task, api_client, parser, overwrite_media):
                        self.context.task_service.mark_task_completed(task.id)
                        success_count += 1
                        logger.info(f"✓ 任务完成")
                    else:
                        self.context.task_service.mark_task_failed(
                            task.id,
                            "处理失败"
                        )
                        failed_count += 1
                        logger.error(f"✗ 任务失败")

                except Exception as e:
                    error_msg = str(e)
                    self.context.task_service.mark_task_failed(task.id, error_msg)
                    failed_count += 1
                    logger.error(f"✗ 任务出错: {error_msg}")

            # 输出统计
            logger.info(f"\n{'='*50}")
            logger.info(f"任务处理完成:")
            logger.info(f"  总计: {len(tasks)}")
            logger.info(f"  成功: {success_count}")
            logger.info(f"  失败: {failed_count}")
            logger.info(f"{'='*50}")

            return failed_count == 0

        except FileNotFoundError as e:
            logger.error(f"✗ 配置错误: {e}")
            return False
        except ValueError as e:
            logger.error(f"✗ Cookie错误: {e}")
            return False
        except Exception as e:
            logger.error(f"✗ 运行任务时发生错误: {e}")
            return False

    def _process_single_task(self, task, api_client: WeiboAPIClient,
                            parser: WeiboParser, overwrite_media: bool) -> bool:
        """处理单个任务"""
        try:
            # 提取用户ID和微博ID
            user_id, weibo_id = api_client.extract_ids_from_url(task.url)
            if not user_id or not weibo_id:
                error_msg = "无法从URL提取用户ID和微博ID,URL格式可能不正确"
                logger.error(error_msg)
                raise ValueError(error_msg)

            # 获取微博数据
            raw_data = api_client.fetch_single_weibo(user_id, weibo_id)
            if not raw_data:
                error_msg = f"获取微博数据失败 (user_id={user_id}, weibo_id={weibo_id}), 微博可能不存在、已删除或为私密内容"
                logger.error(error_msg)
                raise ValueError(error_msg)

            # 解析微博数据
            weibo = parser.parse(raw_data)
            if not weibo:
                error_msg = "解析微博数据失败,数据格式可能异常"
                logger.error(error_msg)
                raise ValueError(error_msg)

            # 保存微博到数据库
            weibo_id = self.context.weibo_service.save_weibo(
                weibo,
                update_if_exists=True
            )

            logger.info(f"  微博已保存 (ID: {weibo_id})")
            logger.info(f"  内容: {weibo.text[:50]}...")

            # 下载媒体文件
            self._download_media(weibo, overwrite_media)

            return True

        except Exception as e:
            error_msg = str(e)
            # 截取过长的错误消息
            if len(error_msg) > 200:
                error_msg = error_msg[:200] + "..."

            logger.error(f"处理任务时出错: {error_msg}")
            # 重新抛出异常,让上层记录错误信息
            raise

    def _download_media(self, weibo, overwrite: bool = False):
        """
        下载微博的媒体文件

        Args:
            weibo: Weibo实例
            overwrite: 是否覆盖已下载的文件
        """
        if not weibo.raw_data:
            return

        try:
            # 提取媒体URL
            parser = self.context.get_parser()
            media_urls = parser.extract_media_urls(weibo.raw_data)

            images = media_urls.get('images', [])
            videos = media_urls.get('videos', [])
            livephotos = media_urls.get('livephotos', [])

            if not any([images, videos, livephotos]):
                logger.info("  无媒体文件")
                return

            logger.info(f"  发现媒体: 图片 {len(images)} 张, 视频 {len(videos)} 个, LivePhoto {len(livephotos)} 个")

            # 创建下载配置
            from core.downloader.media_downloader import DownloadConfig
            cookie = self.context.load_cookie()
            config = DownloadConfig(overwrite=overwrite, cookie=cookie)

            # 创建下载器
            downloader = self.context.get_downloader(config)
            download_service = MediaDownloaderService(
                self.context.media_repo,
                self.context.path_manager
            )

            # 下载图片
            if images:
                logger.info(f"  下载图片...")
                # 提取图片元数据(排除LivePhoto)
                all_image_metadata = parser.extract_image_metadata(weibo.raw_data)
                # 过滤掉LivePhoto的元数据
                livephoto_image_urls = set(parser.extract_livephoto_images(weibo.raw_data))
                image_metadata_list = [
                    m for m in all_image_metadata
                    if m.get('url') not in livephoto_image_urls
                ]

                for idx, image_url in enumerate(images, 1):
                    try:
                        # 检查是否已存在
                        if download_service.media_repo.exists(weibo.id, image_url) and not overwrite:
                            logger.info(f"    [{idx}/{len(images)}] 已存在,跳过")
                            continue

                        # 获取图片元数据
                        width = None
                        height = None
                        if idx - 1 < len(image_metadata_list):
                            metadata = image_metadata_list[idx - 1]
                            width = metadata.get('width')
                            height = metadata.get('height')

                        # 添加记录
                        media_file = download_service.add_media_file(
                            weibo_id=weibo.id,
                            media_type=MediaType.IMAGE,
                            original_url=image_url,
                            width=width,
                            height=height
                        )

                        # 下载图片
                        local_path = downloader.download_image(
                            image_url,
                            weibo.user_id,
                            weibo.bid,
                            idx
                        )

                        if local_path:
                            # 更新状态为完成
                            download_service.mark_download_completed(media_file.id, local_path)
                            logger.info(f"    [{idx}/{len(images)}] ✓ 下载成功")
                        else:
                            # 更新状态为失败
                            download_service.mark_download_failed(media_file.id)
                            logger.warning(f"    [{idx}/{len(images)}] ✗ 下载失败")

                    except Exception as e:
                        logger.error(f"    [{idx}/{len(images)}] 下载出错: {e}")

            # 下载视频
            if videos:
                logger.info(f"  下载视频...")
                for idx, video_url in enumerate(videos, 1):
                    try:
                        # 检查是否已存在
                        if download_service.media_repo.exists(weibo.id, video_url) and not overwrite:
                            logger.info(f"    [{idx}/{len(videos)}] 已存在,跳过")
                            continue

                        # 添加记录
                        media_file = download_service.add_media_file(
                            weibo_id=weibo.id,
                            media_type=MediaType.VIDEO,
                            original_url=video_url
                        )

                        # 下载视频
                        local_path = downloader.download_video(
                            video_url,
                            weibo.user_id,
                            weibo.bid,
                            idx
                        )

                        if local_path:
                            # 更新状态为完成
                            download_service.mark_download_completed(media_file.id, local_path)
                            logger.info(f"    [{idx}/{len(videos)}] ✓ 下载成功")
                        else:
                            # 更新状态为失败
                            download_service.mark_download_failed(media_file.id)
                            logger.warning(f"    [{idx}/{len(videos)}] ✗ 下载失败")

                    except Exception as e:
                        logger.error(f"    [{idx}/{len(videos)}] 下载出错: {e}")

            # 下载LivePhoto
            if livephotos:
                logger.info(f"  下载LivePhoto...")
                # 获取LivePhoto的图片URL列表
                livephoto_image_urls = parser.extract_livephoto_images(weibo.raw_data)

                for idx, (livephoto_url, livephoto_image_url) in enumerate(zip(livephotos, livephoto_image_urls), 1):
                    try:
                        # 先下载LivePhoto的图片
                        image_exists = download_service.media_repo.exists(weibo.id, livephoto_image_url)
                        video_exists = download_service.media_repo.exists(weibo.id, livephoto_url)

                        if image_exists and video_exists and not overwrite:
                            logger.info(f"    [{idx}/{len(livephotos)}] 已存在,跳过")
                            continue

                        # 下载LivePhoto图片
                        if not image_exists or overwrite:
                            image_media_file = download_service.add_media_file(
                                weibo_id=weibo.id,
                                media_type=MediaType.IMAGE,
                                original_url=livephoto_image_url
                            )

                            # 使用LivePhoto图片专用下载方法
                            image_local_path = downloader.download_livephoto_image(
                                livephoto_image_url,
                                weibo.user_id,
                                weibo.bid,
                                idx
                            )

                            if image_local_path:
                                download_service.mark_download_completed(image_media_file.id, image_local_path)

                        # 下载LivePhoto视频
                        if not video_exists or overwrite:
                            video_media_file = download_service.add_media_file(
                                weibo_id=weibo.id,
                                media_type=MediaType.LIVEPHOTO,
                                original_url=livephoto_url
                            )

                            # 使用相同的序号下载视频
                            video_local_path = downloader.download_livephoto(
                                livephoto_url,
                                weibo.user_id,
                                weibo.bid,
                                idx
                            )

                            if video_local_path:
                                download_service.mark_download_completed(video_media_file.id, video_local_path)
                                logger.info(f"    [{idx}/{len(livephotos)}] ✓ 下载成功")
                            else:
                                download_service.mark_download_failed(video_media_file.id)
                                logger.warning(f"    [{idx}/{len(livephotos)}] ✗ 下载失败")

                    except Exception as e:
                        logger.error(f"    [{idx}/{len(livephotos)}] 下载出错: {e}")

        except Exception as e:
            logger.error(f"  下载媒体文件时出错: {e}")


class FavoritesCommand:
    """收藏爬取命令"""

    def __init__(self, context: CLIContext):
        self.context = context

    def execute(self, max_pages: int = 5, add_to_tasks: bool = False):
        """
        执行收藏爬取命令

        Args:
            max_pages: 最大爬取页数
            add_to_tasks: 是否添加到任务队列
        """
        try:
            # 加载cookie
            cookie = self.context.load_cookie()
            api_client = self.context.get_api_client(cookie)
            parser = self.context.get_parser()

            logger.info(f"开始爬取收藏微博 (最大页数: {max_pages})...")

            # 爬取收藏
            weibos = []
            page = 1

            while page <= max_pages:
                logger.info(f"正在获取第 {page} 页...")

                try:
                    # 获取收藏列表
                    favorites_data = api_client.fetch_favorites(page)

                    if not favorites_data:
                        logger.info("没有更多收藏数据")
                        break

                    # 解析微博数据
                    for item in favorites_data:
                        try:
                            # 提取用户ID
                            user_id = str(item.get('user', {}).get('id', ''))

                            # 解析微博
                            weibo = parser.parse(item, user_id)
                            if weibo:
                                weibos.append(weibo)

                        except Exception as e:
                            logger.warning(f"解析收藏微博时出错: {e}")
                            continue

                    page += 1

                    # 添加延迟
                    import time
                    time.sleep(2)

                except Exception as e:
                    logger.error(f"获取第 {page} 页时出错: {e}")
                    break

            if not weibos:
                logger.warning("未获取到任何收藏微博")
                return False

            logger.info(f"✓ 获取到 {len(weibos)} 条收藏微博")

            # 保存到数据库
            saved_count = 0
            for weibo in weibos:
                try:
                    self.context.weibo_service.save_weibo(
                        weibo,
                        update_if_exists=True
                    )
                    saved_count += 1
                except Exception as e:
                    logger.warning(f"保存微博时出错: {e}")

            logger.info(f"✓ 已保存 {saved_count} 条微博到数据库")

            # 如果需要添加到任务队列
            if add_to_tasks:
                added_count = 0
                for weibo in weibos:
                    try:
                        self.context.task_service.add_task(
                            url=weibo.source_url,
                            task_type=TaskType.SINGLE,
                            notes="从收藏自动添加"
                        )
                        added_count += 1
                    except ValueError:
                        # 任务已存在,跳过
                        continue

                logger.info(f"✓ 已添加 {added_count} 个URL到任务队列")

            return True

        except FileNotFoundError as e:
            logger.error(f"✗ 配置错误: {e}")
            return False
        except ValueError as e:
            logger.error(f"✗ Cookie错误: {e}")
            return False
        except Exception as e:
            logger.error(f"✗ 爬取收藏时发生错误: {e}")
            return False


class StatusCommand:
    """状态查询命令"""

    def __init__(self, context: CLIContext):
        self.context = context

    def execute(self, detail: bool = False):
        """
        执行状态查询命令

        Args:
            detail: 是否显示详细信息
        """
        try:
            # 获取任务统计
            stats = self.context.task_service.get_statistics()

            logger.info(f"\n{'='*50}")
            logger.info("任务队列状态:")
            logger.info(f"{'='*50}")
            logger.info(f"总计:     {stats.get('total', 0)}")
            logger.info(f"待处理:   {stats.get('PENDING', 0)}")
            logger.info(f"处理中:   {stats.get('PROCESSING', 0)}")
            logger.info(f"已完成:   {stats.get('COMPLETED', 0)}")
            logger.info(f"失败:     {stats.get('FAILED', 0)}")
            logger.info(f"{'='*50}\n")

            # 获取微博统计
            weibo_stats = self.context.weibo_service.get_statistics()
            logger.info(f"微博数据统计:")
            logger.info(f"{'='*50}")
            logger.info(f"总计:     {weibo_stats.get('total', 0)}")
            logger.info(f"原创:     {weibo_stats.get('original', 0)}")
            logger.info(f"转发:     {weibo_stats.get('retweet', 0)}")
            logger.info(f"{'='*50}\n")

            # 如果需要详细信息
            if detail:
                # 显示最近的待处理任务
                pending_tasks = self.context.task_service.get_pending_tasks(limit=10)
                if pending_tasks:
                    logger.info("最近10个待处理任务:")
                    for task in pending_tasks:
                        logger.info(f"  [ID:{task.id}] {task.url}")
                        if task.notes:
                            logger.info(f"      备注: {task.notes}")
                    logger.info("")

                # 显示失败的任务
                failed_tasks = self.context.task_service.get_all_tasks(
                    status=TaskStatus.FAILED,
                    limit=10
                )
                if failed_tasks:
                    logger.info("最近10个失败任务:")
                    for task in failed_tasks:
                        logger.info(f"  [ID:{task.id}] {task.url}")
                        if task.error_message:
                            logger.info(f"      错误: {task.error_message}")
                    logger.info("")

            return True

        except Exception as e:
            logger.error(f"✗ 查询状态时发生错误: {e}")
            return False


class ExportCommand:
    """导出数据命令"""

    def __init__(self, context: CLIContext):
        self.context = context

    def execute(self,
                output_path: str = None,
                format: str = 'csv',
                category: str = None,
                limit: int = None):
        """
        执行导出数据命令

        Args:
            output_path: 输出文件路径
            format: 导出格式 (csv/json)
            category: 按分类过滤
            limit: 限制导出数量
        """
        try:
            # 构建过滤条件
            filters = {}
            if category:
                filters['category'] = category

            # 获取微博列表
            weibos = self.context.weibo_service.list_weibos(
                filters=filters if filters else None,
                limit=limit or 100
            )

            if not weibos:
                logger.warning("没有数据可导出")
                return False

            logger.info(f"找到 {len(weibos)} 条微博")

            # 确定输出路径
            if output_path is None:
                output_path = str(self.context.path_manager.get_base_dir() / f"export_{category or 'all'}.{format}")

            # 导出
            if format == 'json':
                self._export_json(weibos, output_path)
            else:
                self._export_csv(weibos, output_path)

            logger.info(f"✓ 数据已导出到: {output_path}")
            return True

        except Exception as e:
            logger.error(f"✗ 导出数据时发生错误: {e}")
            return False

    def _export_csv(self, weibos, output_path: str):
        """导出为CSV格式"""
        import csv

        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)

            # 写入表头
            writer.writerow([
                '微博ID', '用户ID', 'Bid', '文本', '发布时间',
                '是否转发', '分类', '标签', 'URL'
            ])

            # 写入数据
            for weibo in weibos:
                writer.writerow([
                    weibo.weibo_id,
                    weibo.user_id,
                    weibo.bid,
                    weibo.text,
                    weibo.publish_time,
                    weibo.is_retweet,
                    weibo.category,
                    ','.join(weibo.tags) if weibo.tags else '',
                    weibo.source_url
                ])

    def _export_json(self, weibos, output_path: str):
        """导出为JSON格式"""
        import json

        data = []
        for weibo in weibos:
            data.append({
                'weibo_id': weibo.weibo_id,
                'user_id': weibo.user_id,
                'bid': weibo.bid,
                'text': weibo.text,
                'publish_time': weibo.publish_time.isoformat() if weibo.publish_time else None,
                'is_retweet': weibo.is_retweet,
                'category': weibo.category,
                'tags': weibo.tags,
                'source_url': weibo.source_url
            })

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
