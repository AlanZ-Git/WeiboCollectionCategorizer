"""
数据库初始化脚本
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.migrations import DatabaseMigration


def main():
    """初始化数据库"""
    print("=" * 50)
    print("微博爬虫 - 数据库初始化")
    print("=" * 50)

    # 初始化路径管理器
    print("\n1. 初始化路径管理器...")
    path_manager = PathManager()
    print(f"   基础目录: {path_manager.get_base_dir()}")
    print(f"   数据库路径: {path_manager.get_db_path()}")

    # 初始化数据库连接
    print("\n2. 初始化数据库连接...")
    db = DatabaseConnection(str(path_manager.get_db_path()))
    print(f"   数据库文件: {db.db_path}")

    # 创建表
    print("\n3. 创建数据库表...")
    migration = DatabaseMigration(db)
    migration.create_all_tables()

    # 显示数据库信息
    print("\n4. 数据库信息:")
    info = migration.get_database_info()
    for table in info['tables']:
        count = info['table_counts'][table]
        print(f"   - {table}: {count} 条记录")

    print("\n" + "=" * 50)
    print("✓ 数据库初始化完成!")
    print("=" * 50)


if __name__ == '__main__':
    main()
