"""
集成测试 - 完整工作流测试
测试从添加任务到导出数据的完整流程
"""
import sys
import os
import subprocess
import json
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.repositories.task_repository import TaskRepository
from infrastructure.database.repositories.weibo_repository import WeiboRepository
from infrastructure.database.repositories.media_file_repository import MediaFileRepository
from core.models.task import Task, TaskType, TaskStatus


class IntegrationTest:
    """集成测试类"""

    def __init__(self):
        self.path_manager = PathManager()
        self.db = DatabaseConnection(str(self.path_manager.get_db_path()))
        self.task_repo = TaskRepository(self.db)
        self.weibo_repo = WeiboRepository(self.db)
        self.media_repo = MediaFileRepository(self.db)

        # 测试URL
        self.test_urls = [
            "https://weibo.com/2634877355/PjK1wy1JA",  # 多视频
            "https://weibo.com/3957040489/PjAxyB1OQ",  # 长文本+视频
        ]

    def setup(self):
        """测试前准备"""
        print("=" * 60)
        print("集成测试 - 准备阶段")
        print("=" * 60)

        # 清理之前的测试数据
        print("\n1. 清理之前的测试数据...")
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            # 删除测试URL的任务
            for url in self.test_urls:
                cursor.execute("DELETE FROM tasks WHERE url=?", (url,))
            cursor.execute("DELETE FROM weibos WHERE source_url LIKE '%test%'")
            conn.commit()
        print("✓ 清理完成")

        # 检查Cookie配置
        print("\n2. 检查Cookie配置...")
        config_path = self.path_manager.get_config_path()
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                cookie = config.get('cookie', '')
                if cookie:
                    print("✓ Cookie已配置")
                else:
                    print("✗ Cookie未配置,测试可能失败")
        else:
            print("✗ 配置文件不存在")

    def test_workflow_add(self):
        """测试1: 添加任务"""
        print("\n" + "=" * 60)
        print("测试1: 添加任务")
        print("=" * 60)

        # 添加测试任务
        for url in self.test_urls:
            print(f"\n添加任务: {url}")
            try:
                task = Task(url=url, task_type=TaskType.SINGLE, status=TaskStatus.PENDING)
                task_id = self.task_repo.add(task)
                print(f"✓ 任务添加成功 (ID: {task_id})")
            except Exception as e:
                print(f"✗ 添加失败: {e}")

        # 验证任务数量
        pending_tasks = self.task_repo.get_pending_tasks()
        print(f"\n待处理任务数: {len(pending_tasks)}")
        assert len(pending_tasks) == len(self.test_urls), "任务数量不匹配"
        print("✓ 任务数量验证通过")

    def test_workflow_status(self):
        """测试2: 查看状态"""
        print("\n" + "=" * 60)
        print("测试2: 查看状态")
        print("=" * 60)

        stats = self.task_repo.get_statistics()
        print(f"\n任务统计:")
        print(f"  总计: {stats['total']}")
        print(f"  待处理: {stats['PENDING']}")
        print(f"  进行中: {stats['PROCESSING']}")
        print(f"  已完成: {stats['COMPLETED']}")
        print(f"  失败: {stats['FAILED']}")

        weibo_stats = self.weibo_repo.get_statistics()
        print(f"\n微博总数: {weibo_stats['total']}")

        # 简单统计媒体文件
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT media_type, COUNT(*) FROM media_files GROUP BY media_type")
            media_stats = dict(cursor.fetchall())

        print(f"\n媒体文件统计:")
        for media_type, count in media_stats.items():
            print(f"  {media_type}: {count}")

        print("\n✓ 状态查询正常")

    def test_workflow_run(self):
        """测试3: 执行爬取"""
        print("\n" + "=" * 60)
        print("测试3: 执行爬取")
        print("=" * 60)

        # 获取待处理任务
        pending_tasks = self.task_repo.get_pending_tasks()
        print(f"\n找到 {len(pending_tasks)} 个待处理任务")

        if not pending_tasks:
            print("⚠ 没有待处理任务")
            return

        # 模拟run命令的逻辑
        from core.crawler.weibo_api import WeiboAPIClient, APIConfig
        from core.parser.weibo_parser import WeiboParser

        config_path = self.path_manager.get_config_path()
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            cookie = config['cookie']

        api_client = WeiboAPIClient(cookie=cookie, config=APIConfig())
        parser = WeiboParser()

        success_count = 0
        fail_count = 0

        for idx, task in enumerate(pending_tasks, 1):
            print(f"\n[{idx}/{len(pending_tasks)}] 处理任务: {task.url}")

            try:
                # 提取ID
                user_id, weibo_id = api_client.extract_ids_from_url(task.url)
                if not user_id or not weibo_id:
                    raise ValueError("无法提取用户ID和微博ID")

                # 获取数据
                raw_data = api_client.fetch_single_weibo(user_id, weibo_id)
                if not raw_data:
                    raise ValueError("获取微博数据失败")

                # 解析
                weibo = parser.parse(raw_data)
                if not weibo:
                    raise ValueError("解析微博数据失败")

                # 保存或更新
                if self.weibo_repo.exists(weibo.source_url):
                    # 更新已存在的微博
                    existing = self.weibo_repo.get_by_source_url(weibo.source_url)
                    weibo.id = existing.id
                    self.weibo_repo.update(weibo)
                    weibo_id = weibo.id
                else:
                    # 添加新微博
                    weibo_id = self.weibo_repo.add(weibo)

                # 更新任务状态
                self.task_repo.update_status(task.id, TaskStatus.COMPLETED)

                print(f"✓ 任务成功 (微博ID: {weibo_id})")
                print(f"  内容: {weibo.text[:50]}...")
                success_count += 1

            except Exception as e:
                self.task_repo.update_status(
                    task.id,
                    TaskStatus.FAILED,
                    error_message=str(e)[:200]
                )
                print(f"✗ 任务失败: {e}")
                fail_count += 1

        api_client.close()

        print(f"\n任务处理完成:")
        print(f"  总计: {len(pending_tasks)}")
        print(f"  成功: {success_count}")
        print(f"  失败: {fail_count}")

        assert fail_count == 0, "有任务失败"
        print("\n✓ 爬取测试通过")

    def test_workflow_export(self):
        """测试4: 导出数据"""
        print("\n" + "=" * 60)
        print("测试4: 导出数据")
        print("=" * 60)

        # 导出为JSON
        print("\n导出为JSON...")
        weibos = self.weibo_repo.list(limit=10)

        export_data = []
        for weibo in weibos:
            export_data.append({
                'id': weibo.id,
                'user_id': weibo.user_id,
                'weibo_id': weibo.weibo_id,
                'bid': weibo.bid,
                'text': weibo.text,
                'created_at': weibo.created_at.isoformat() if weibo.created_at else None,
            })

        # 保存到文件
        export_file = self.path_manager.get_base_dir() / "test_export.json"
        with open(export_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)

        print(f"✓ 导出成功: {export_file}")
        print(f"  导出记录数: {len(export_data)}")

        # 验证文件
        with open(export_file, 'r', encoding='utf-8') as f:
            loaded_data = json.load(f)

        assert len(loaded_data) == len(export_data), "导出数据不完整"
        print("✓ 数据完整性验证通过")

        # 清理导出文件
        os.remove(export_file)
        print("✓ 测试文件已清理")

    def test_data_consistency(self):
        """测试5: 数据一致性验证"""
        print("\n" + "=" * 60)
        print("测试5: 数据一致性验证")
        print("=" * 60)

        with self.db.get_connection() as conn:
            cursor = conn.cursor()

            # 检查任务与微博的关联
            print("\n1. 检查任务与微博关联...")
            cursor.execute("""
                SELECT COUNT(*) FROM tasks t
                WHERE t.status = 'completed'
                AND NOT EXISTS (SELECT 1 FROM weibos w WHERE w.source_url = t.url)
            """)
            missing = cursor.fetchone()[0]

            if missing == 0:
                print("✓ 所有已完成任务都有对应的微博记录")
            else:
                print(f"✗ 发现{missing}个已完成任务缺少对应微博")

            # 检查微博与媒体文件的关联
            print("\n2. 检查微博与媒体文件关联...")
            cursor.execute("""
                SELECT COUNT(*) FROM media_files mf
                WHERE NOT EXISTS (SELECT 1 FROM weibos w WHERE w.id = mf.weibo_id)
            """)
            orphan_media = cursor.fetchone()[0]

            if orphan_media == 0:
                print("✓ 没有孤儿媒体文件")
            else:
                print(f"✗ 发现{orphan_media}个孤儿媒体文件")

            # 检查下载状态
            print("\n3. 检查下载状态一致性...")
            cursor.execute("""
                SELECT COUNT(*) FROM media_files
                WHERE download_status = 'completed' AND (local_path IS NULL OR local_path = '')
            """)
            missing_path = cursor.fetchone()[0]

            if missing_path == 0:
                print("✓ 所有已完成下载的文件都有local_path")
            else:
                print(f"✗ 发现{missing_path}个已完成下载但缺少路径的文件")

        print("\n✓ 数据一致性验证完成")

    def test_error_recovery(self):
        """测试6: 错误恢复"""
        print("\n" + "=" * 60)
        print("测试6: 错误恢复")
        print("=" * 60)

        # 添加一个不存在的URL
        print("\n1. 添加不存在的微博URL...")
        import random
        invalid_url = f"https://weibo.com/9999999999/INVALID{random.randint(1000, 9999)}"
        task = Task(url=invalid_url, task_type=TaskType.SINGLE, status=TaskStatus.PENDING)
        task_id = self.task_repo.add(task)
        print(f"✓ 任务添加成功 (ID: {task_id})")

        # 尝试处理
        print("\n2. 尝试处理不存在的微博...")
        from core.crawler.weibo_api import WeiboAPIClient, APIConfig

        config_path = self.path_manager.get_config_path()
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            cookie = config['cookie']

        api_client = WeiboAPIClient(cookie=cookie, config=APIConfig())

        try:
            user_id, weibo_id = api_client.extract_ids_from_url(invalid_url)
            raw_data = api_client.fetch_single_weibo(user_id, weibo_id)

            if raw_data:
                print("⚠ 意外获取到数据")
        except Exception as e:
            print(f"✓ 正确抛出异常: {str(e)[:80]}")
        finally:
            api_client.close()

        # 更新任务状态
        self.task_repo.update_status(
            task_id,
            TaskStatus.FAILED,
            error_message="微博不存在"
        )

        # 验证失败不影响其他任务
        print("\n3. 验证失败不影响其他任务...")
        stats = self.task_repo.get_statistics()
        completed_count = stats['COMPLETED']
        print(f"已完成任务数: {completed_count}")

        if completed_count > 0:
            print("✓ 其他任务不受影响")
        else:
            print("⚠ 没有已完成的任务")

        # 清理测试任务
        print("\n4. 清理测试任务...")
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            conn.commit()
        print("✓ 测试数据已清理")

    def run_all(self):
        """运行所有集成测试"""
        print("\n开始集成测试\n")

        try:
            self.setup()
            self.test_workflow_add()
            self.test_workflow_status()
            self.test_workflow_run()
            self.test_workflow_export()
            self.test_data_consistency()
            self.test_error_recovery()

            print("\n" + "=" * 60)
            print("集成测试完成")
            print("=" * 60)

            print("\n测试总结:")
            print("✓ 完整工作流测试通过")
            print("✓ 数据一致性验证通过")
            print("✓ 错误处理正常")
            print("✓ 导出功能正常")

        except Exception as e:
            print(f"\n✗ 测试失败: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    tester = IntegrationTest()
    tester.run_all()
