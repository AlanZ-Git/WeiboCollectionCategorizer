"""检查数据库"""
import sqlite3
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from infrastructure.storage.path_manager import PathManager

path_manager = PathManager()
db_path = path_manager.get_db_path()

print(f"数据库路径: {db_path}")

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

print("\n任务13的信息:")
cursor.execute('SELECT id, url, status, error_message, retry_count FROM tasks WHERE id=13')
result = cursor.fetchone()

if result:
    print(f"  ID: {result[0]}")
    print(f"  URL: {result[1]}")
    print(f"  状态: {result[2]}")
    print(f"  错误信息: {result[3]}")
    print(f"  重试次数: {result[4]}")
else:
    print("  未找到任务13")

print("\n所有失败的任务:")
cursor.execute('SELECT id, url, status, error_message FROM tasks WHERE status="failed"')
results = cursor.fetchall()

for r in results:
    print(f"  ID {r[0]}: {r[1][:50]}")
    print(f"    错误: {r[3][:80] if r[3] else 'None'}")

conn.close()
