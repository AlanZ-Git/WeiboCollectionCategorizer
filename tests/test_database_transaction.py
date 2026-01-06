"""
数据库事务和数据完整性测试
测试中途中断、数据一致性等场景
"""
import sys
import os
import sqlite3

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.repositories.task_repository import TaskRepository
from infrastructure.database.repositories.weibo_repository import WeiboRepository
from infrastructure.database.repositories.media_file_repository import MediaFileRepository
from core.models.task import TaskType, TaskStatus


def test_database_transaction():
    """测试数据库事务"""
    print("=" * 60)
    print("测试: 数据库事务")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    # 测试事务回滚
    print("\n1. 测试事务回滚")
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()

            # 开始一个事务
            cursor.execute("INSERT INTO tasks (url, task_type, status) VALUES (?, ?, ?)",
                         ("https://test.com/rollback", TaskType.SINGLE.value, TaskStatus.PENDING.value))

            # 故意抛出异常,触发回滚
            raise Exception("测试回滚")

    except Exception as e:
        print(f"✓ 异常抛出: {e}")

    # 检查数据是否回滚
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE url='https://test.com/rollback'")
        count = cursor.fetchone()[0]

        if count == 0:
            print("✓ 事务已正确回滚,数据未插入")
        else:
            print(f"✗ 事务未回滚,找到{count}条记录")


def test_data_consistency():
    """测试数据一致性"""
    print("\n" + "=" * 60)
    print("测试: 数据一致性")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))
    task_repo = TaskRepository(db)
    weibo_repo = WeiboRepository(db)
    media_repo = MediaFileRepository(db)

    print("\n2. 检查微博与媒体文件的关联")
    # 查询所有有媒体文件的微博
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 检查media_files表中所有weibo_id是否在weibos表中存在
        cursor.execute("""
            SELECT COUNT(*) FROM media_files mf
            WHERE NOT EXISTS (SELECT 1 FROM weibos w WHERE w.id = mf.weibo_id)
        """)
        orphan_media = cursor.fetchone()[0]

        if orphan_media == 0:
            print("✓ 没有孤儿媒体文件,所有media_files都关联到有效的weibo")
        else:
            print(f"✗ 发现{orphan_media}个孤儿媒体文件(weibo_id不存在)")

    print("\n3. 检查任务与微博的关联")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 统计已完成任务及其关联的微博
        cursor.execute("""
            SELECT COUNT(*) FROM tasks t
            WHERE t.status = 'completed'
            AND NOT EXISTS (SELECT 1 FROM weibos w WHERE w.source_url = t.url)
        """)
        missing_weibo = cursor.fetchone()[0]

        if missing_weibo == 0:
            print("✓ 所有已完成任务都有对应的微博记录")
        else:
            print(f"⚠ 发现{missing_weibo}个已完成任务没有对应的微博记录")


def test_foreign_keys():
    """测试外键约束"""
    print("\n" + "=" * 60)
    print("测试: 外键约束")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n4. 测试插入无效weibo_id的媒体文件")
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()

            # 尝试插入一个不存在的weibo_id
            # 注意: 由于当前数据库设计没有显式的外键约束,这个测试主要验证逻辑一致性
            cursor.execute("""
                INSERT INTO media_files (weibo_id, media_type, original_url, download_status)
                VALUES (?, ?, ?, ?)
            """, (999999, 'image', 'https://test.com/test.jpg', 'pending'))

            conn.commit()

            # 检查是否成功插入
            cursor.execute("SELECT COUNT(*) FROM media_files WHERE weibo_id=999999")
            count = cursor.fetchone()[0]

            print(f"⚠ 插入了{count}条孤儿记录(数据库没有外键约束)")

            # 清理测试数据
            cursor.execute("DELETE FROM media_files WHERE weibo_id=999999")
            conn.commit()
            print("✓ 测试数据已清理")

    except Exception as e:
        print(f"✗ 外键约束错误: {e}")


def test_statistics_accuracy():
    """测试统计数据准确性"""
    print("\n" + "=" * 60)
    print("测试: 统计数据准确性")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n5. 验证统计数据一致性")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 统计各种状态的任务
        cursor.execute("SELECT status, COUNT(*) FROM tasks GROUP BY status")
        task_stats = dict(cursor.fetchall())

        print(f"  任务统计: {task_stats}")

        # 统计微博总数
        cursor.execute("SELECT COUNT(*) FROM weibos")
        weibo_count = cursor.fetchone()[0]

        print(f"  微博总数: {weibo_count}")

        # 统计媒体文件
        cursor.execute("SELECT media_type, COUNT(*) FROM media_files GROUP BY media_type")
        media_stats = dict(cursor.fetchall())

        print(f"  媒体文件统计: {media_stats}")

        # 验证: 每个微博的媒体文件数量
        cursor.execute("""
            SELECT w.id, COUNT(mf.id) as media_count
            FROM weibos w
            LEFT JOIN media_files mf ON w.id = mf.weibo_id
            GROUP BY w.id
            HAVING media_count > 0
            LIMIT 5
        """)
        results = cursor.fetchall()

        print(f"\n  示例微博的媒体文件数量:")
        for weibo_id, count in results:
            print(f"    微博ID {weibo_id}: {count}个媒体文件")


def test_download_status_integrity():
    """测试下载状态完整性"""
    print("\n" + "=" * 60)
    print("测试: 下载状态完整性")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n6. 检查下载状态一致性")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 检查已完成下载的文件是否有local_path
        cursor.execute("""
            SELECT COUNT(*) FROM media_files
            WHERE download_status = 'completed' AND (local_path IS NULL OR local_path = '')
        """)
        missing_path = cursor.fetchone()[0]

        if missing_path == 0:
            print("✓ 所有已完成下载的文件都有local_path")
        else:
            print(f"⚠ 发现{missing_path}个已完成下载但缺少local_path的记录")

        # 检查待下载的文件不应有local_path
        cursor.execute("""
            SELECT COUNT(*) FROM media_files
            WHERE download_status = 'pending' AND local_path IS NOT NULL AND local_path != ''
        """)
        premature_path = cursor.fetchone()[0]

        if premature_path == 0:
            print("✓ 所有待下载文件都没有local_path")
        else:
            print(f"⚠ 发现{premature_path}个待下载文件已有local_path")


def main():
    """运行所有测试"""
    print("开始数据库事务和数据完整性测试\n")

    try:
        test_database_transaction()
        test_data_consistency()
        test_foreign_keys()
        test_statistics_accuracy()
        test_download_status_integrity()

        print("\n" + "=" * 60)
        print("测试完成")
        print("=" * 60)

    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
