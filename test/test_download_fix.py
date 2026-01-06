"""
测试媒体下载修复 - 验证Cookie和Referer是否正确设置

问题: 下载的媒体文件全部返回403 Forbidden
原因: 微博媒体URL有防盗链保护,需要Cookie和Referer
修复: 在DownloadConfig中添加cookie和referer字段
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.repositories.media_file_repository import MediaFileRepository
from core.downloader.media_downloader import MediaDownloader, DownloadConfig
from core.models.media_file import DownloadStatus


def test_download_with_cookie():
    """测试带Cookie的下载功能"""
    print("=" * 60)
    print("测试媒体下载修复 - Cookie和Referer支持")
    print("=" * 60)

    # 初始化
    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))
    media_repo = MediaFileRepository(db)

    # 查询任意一个媒体URL进行测试
    # 先尝试获取最近的一个微博的媒体文件
    import sqlite3
    conn = sqlite3.connect(str(path_manager.get_db_path()))
    cursor = conn.execute("SELECT DISTINCT weibo_id FROM media_files LIMIT 1")
    row = cursor.fetchone()
    conn.close()

    if not row:
        print("\n❌ 数据库中没有媒体文件记录")
        print("请先运行: python main.py run <weibo_url>")
        return

    weibo_id = row[0]
    media_list = media_repo.get_by_weibo_id(weibo_id)

    if not media_list:
        print("\n❌ 没有找到媒体文件")
        print("请先运行: python main.py run <weibo_url>")
        return

    # 选择第一个媒体文件
    media = media_list[0]
    print(f"\n找到媒体文件:")
    print(f"  ID: {media.id}")
    print(f"  状态: {media.download_status.value}")
    print(f"  类型: {media.media_type.value}")
    print(f"  URL: {media.original_url}")

    # 加载Cookie
    import json
    config_file = path_manager.get_config_path()
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)

    cookie = config.get('cookie', '').strip()
    if not cookie:
        print("\n❌ 配置文件中未找到Cookie")
        print("请在config/setting.json中设置你的微博Cookie")
        return

    print(f"\nCookie长度: {len(cookie)} 字符")
    print(f"Cookie前缀: {cookie[:50]}...")

    # 创建带Cookie的下载配置
    download_config = DownloadConfig(
        cookie=cookie,
        referer="https://weibo.com",
        timeout=30,
        max_retries=2
    )

    # 测试请求头是否正确设置
    downloader = MediaDownloader(path_manager, download_config)

    print(f"\n下载器请求头:")
    print(f"  User-Agent: {downloader.session.headers.get('User-Agent')[:60]}...")
    print(f"  Referer: {downloader.session.headers.get('Referer')}")
    print(f"  Cookie: {downloader.session.headers.get('Cookie')[:60]}...")

    # 测试HEAD请求(检查URL是否可访问)
    print(f"\n测试URL可访问性...")
    try:
        response = downloader.session.head(
            media.original_url,
            timeout=10,
            allow_redirects=True
        )

        print(f"  HTTP状态码: {response.status_code}")

        if response.status_code == 200:
            print(f"  ✓ URL可访问! Content-Type: {response.headers.get('Content-Type', 'N/A')}")

            # 尝试实际下载
            print(f"\n尝试下载文件...")
            filename = f"test_{media.media_type.value}_download"
            save_path = path_manager.get_media_path(filename)

            success = downloader.download_file(media.original_url, save_path)

            if success and save_path.exists():
                file_size = save_path.stat().st_size
                print(f"  ✓ 下载成功!")
                print(f"  文件大小: {file_size} 字节 ({file_size / 1024:.2f} KB)")
                print(f"  保存路径: {save_path}")

                # 更新数据库状态
                media_repo.update_status(media.id, DownloadStatus.COMPLETED, str(save_path))
                print(f"\n✓ 数据库状态已更新为COMPLETED")

                # 清理测试文件
                save_path.unlink()
                print(f"✓ 测试文件已清理")

            else:
                print(f"  ✗ 下载失败")

        elif response.status_code == 403:
            print(f"  ✗ 403 Forbidden - 可能需要额外的Cookie或Referer配置")
            print(f"  响应头: {dict(response.headers)}")

        else:
            print(f"  ✗ 无法访问: {response.status_code}")
            print(f"  响应头: {dict(response.headers)}")

    except Exception as e:
        print(f"  ✗ 请求失败: {e}")

    downloader.close()
    # DatabaseConnection是上下文管理器,不需要手动close

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    test_download_with_cookie()
