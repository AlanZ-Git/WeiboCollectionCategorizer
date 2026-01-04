"""
数据库迁移和初始化脚本
"""

# 任务队列表
TASKS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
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

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_type ON tasks(task_type);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
"""

# 微博表
WEIBOS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS weibos (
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
    category TEXT,
    tags TEXT,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_weibos_source_url ON weibos(source_url);
CREATE INDEX IF NOT EXISTS idx_weibos_user_id ON weibos(user_id);
CREATE INDEX IF NOT EXISTS idx_weibos_publish_time ON weibos(publish_time DESC);
CREATE INDEX IF NOT EXISTS idx_weibos_category ON weibos(category);
CREATE INDEX IF NOT EXISTS idx_weibos_is_retweet ON weibos(is_retweet);
"""

# 媒体文件表
MEDIA_FILES_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS media_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    weibo_id INTEGER NOT NULL,
    media_type TEXT NOT NULL,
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

CREATE INDEX IF NOT EXISTS idx_media_weibo_id ON media_files(weibo_id);
CREATE INDEX IF NOT EXISTS idx_media_type ON media_files(media_type);
CREATE INDEX IF NOT EXISTS idx_media_status ON media_files(download_status);
"""


class DatabaseMigration:
    """数据库迁移管理"""

    def __init__(self, db_connection):
        """
        初始化数据库迁移管理器

        Args:
            db_connection: DatabaseConnection实例
        """
        self.db = db_connection

    def create_all_tables(self):
        """创建所有表"""
        if not self.db.table_exists('tasks'):
            self.db.execute_script(TASKS_TABLE_SQL)
            print("✓ 创建tasks表")

        if not self.db.table_exists('weibos'):
            self.db.execute_script(WEIBOS_TABLE_SQL)
            print("✓ 创建weibos表")

        if not self.db.table_exists('media_files'):
            self.db.execute_script(MEDIA_FILES_TABLE_SQL)
            print("✓ 创建media_files表")

        print("✓ 所有表创建完成")

    def drop_all_tables(self):
        """删除所有表 (慎用)"""
        with self.db.get_connection() as conn:
            conn.execute("DROP TABLE IF EXISTS media_files")
            conn.execute("DROP TABLE IF EXISTS weibos")
            conn.execute("DROP TABLE IF EXISTS tasks")
        print("✓ 所有表已删除")

    def get_database_info(self) -> dict:
        """
        获取数据库信息

        Returns:
            dict: 数据库信息
        """
        info = {
            'tables': [],
            'table_counts': {}
        }

        with self.db.get_connection() as conn:
            # 获取所有表名
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            info['tables'] = [row[0] for row in cursor]

            # 获取每个表的记录数
            for table in info['tables']:
                cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
                info['table_counts'][table] = cursor.fetchone()[0]

        return info
