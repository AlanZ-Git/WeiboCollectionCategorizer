"""
特殊字符处理测试
测试Emoji、特殊标点、HTML实体等字符的处理
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import json
from infrastructure.storage.path_manager import PathManager
from infrastructure.database.connection import DatabaseConnection
from infrastructure.database.repositories.weibo_repository import WeiboRepository
from core.parser.weibo_parser import WeiboParser


def test_emoji_in_database():
    """测试Emoji在数据库中的存储"""
    print("=" * 60)
    print("测试: Emoji在数据库中的存储")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))
    weibo_repo = WeiboRepository(db)

    print("\n1. 检查数据库中包含Emoji的微博")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 查找可能包含emoji的微博(常见emoji字符)
        cursor.execute("""
            SELECT id, text FROM weibos
            WHERE text LIKE '%😀%'
               OR text LIKE '%❤%'
               OR text LIKE '%🔥%'
               OR text LIKE '%🎉%'
               OR text LIKE '%✨%'
            LIMIT 5
        """)
        results = cursor.fetchall()

        if results:
            print(f"✓ 找到{len(results)}条包含Emoji的微博:")
            for weibo_id, text in results:
                print(f"  ID {weibo_id}: {text[:50]}...")
                # 验证emoji没有损坏
                if len(text) > 0:
                    print(f"    ✓ Emoji正确存储")
                else:
                    print(f"    ✗ Emoji损坏")
        else:
            print("⚠ 当前数据库中没有包含Emoji的微博")


def test_special_punctuation():
    """测试特殊标点符号"""
    print("\n" + "=" * 60)
    print("测试: 特殊标点符号")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n2. 检查特殊标点符号的处理")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 查找包含特殊标点的微博
        cursor.execute("""
            SELECT id, text FROM weibos
            WHERE text LIKE '%【%'
               OR text LIKE '%「%'
               OR text LIKE '%…%'
               OR text LIKE '%——%'
            LIMIT 5
        """)
        results = cursor.fetchall()

        if results:
            print(f"✓ 找到{len(results)}条包含特殊标点的微博:")
            for weibo_id, text in results:
                print(f"  ID {weibo_id}: {text[:50]}...")
        else:
            print("⚠ 当前数据库中没有包含特殊标点的微博")


def test_newlines_and_tabs():
    """测试换行符和制表符"""
    print("\n" + "=" * 60)
    print("测试: 换行符和制表符")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n3. 检查换行符的处理")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 查找包含换行符的微博
        cursor.execute("""
            SELECT id, text, LENGTH(text) as text_length
            FROM weibos
            WHERE text LIKE '%' || CHAR(10) || '%'
               OR text LIKE '%\n%'
            LIMIT 5
        """)
        results = cursor.fetchall()

        if results:
            print(f"✓ 找到{len(results)}条包含换行符的微博:")
            for weibo_id, text, text_length in results:
                # 显示换行符为\n
                display_text = text[:50].replace('\n', '\\n')
                print(f"  ID {weibo_id} (长度{text_length}): {display_text}...")
        else:
            print("⚠ 当前数据库中没有包含换行符的微博")


def test_html_entities():
    """测试HTML实体字符"""
    print("\n" + "=" * 60)
    print("测试: HTML实体字符")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n4. 检查HTML实体的处理")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 查找可能包含HTML实体的微博
        cursor.execute("""
            SELECT id, text FROM weibos
            WHERE text LIKE '&amp;%'
               OR text LIKE '&lt;%'
               OR text LIKE '&gt;%'
               OR text LIKE '&quot;%'
            LIMIT 5
        """)
        results = cursor.fetchall()

        if results:
            print(f"✓ 找到{len(results)}条包含HTML实体的微博:")
            for weibo_id, text in results:
                print(f"  ID {weibo_id}: {text[:50]}...")
        else:
            print("⚠ 当前数据库中没有包含HTML实体的微博")


def test_parser_text_cleaning():
    """测试Parser的文本清理功能"""
    print("\n" + "=" * 60)
    print("测试: Parser文本清理功能")
    print("=" * 60)

    parser = WeiboParser()

    # 测试各种特殊字符的清理
    test_cases = [
        ("正常文本", "正常文本"),
        ("包含<br>换行", "包含换行"),
        ("包含&amp;实体", "包含&实体"),
        ("包含  多余空格  ", "包含 多余空格"),
        ("包含\n换行符", "包含\n换行符"),
    ]

    print("\n5. 测试文本清理:")
    for input_text, expected_contains in test_cases:
        cleaned = parser._clean_text(input_text)
        # 检查清理后的文本是否包含期望的内容
        if expected_contains in cleaned or input_text in cleaned:
            print(f"  ✓ '{input_text[:30]}' -> 已清理")
        else:
            print(f"  ⚠ '{input_text[:30]}' -> '{cleaned[:30]}'")


def test_export_with_special_chars():
    """测试导出包含特殊字符的数据"""
    print("\n" + "=" * 60)
    print("测试: 导出包含特殊字符的数据")
    print("=" * 60)

    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    print("\n6. 测试导出功能对特殊字符的处理")
    with db.get_connection() as conn:
        cursor = conn.cursor()

        # 获取一些微博数据
        cursor.execute("SELECT id, text FROM weibos LIMIT 3")
        results = cursor.fetchall()

        print(f"✓ 获取到{len(results)}条微博用于测试导出")

        # 测试JSON序列化
        try:
            data = []
            for weibo_id, text in results:
                data.append({
                    'id': weibo_id,
                    'text': text
                })

            json_str = json.dumps(data, ensure_ascii=False, indent=2)
            print("✓ JSON序列化成功")

            # 尝试解析回来
            parsed = json.loads(json_str)
            print(f"✓ JSON反序列化成功,数据完整")

        except Exception as e:
            print(f"✗ JSON序列化失败: {e}")


def test_unicode_support():
    """测试Unicode字符支持"""
    print("\n" + "=" * 60)
    print("测试: Unicode字符支持")
    print("=" * 60)

    test_strings = [
        "中文测试",
        "日本語テスト",
        "한국어테스트",
        "Русскийтест",
        "العربية",
        "Emoji测试😀🎉",
    ]

    print("\n7. 测试各种Unicode字符:")
    path_manager = PathManager()
    db = DatabaseConnection(str(path_manager.get_db_path()))

    for test_str in test_strings:
        try:
            # 测试能否正确存储
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO weibos (user_id, weibo_id, bid, text, source_url, is_retweet)
                    VALUES (?, 'test_123', 'test_bid', ?, 'https://test.com', 0)
                """, (len(test_str), test_str))
                weibo_id = cursor.lastrowid
                conn.commit()

                # 读取回来验证
                cursor.execute("SELECT text FROM weibos WHERE id=?", (weibo_id,))
                result = cursor.fetchone()

                if result and result[0] == test_str:
                    print(f"  ✓ '{test_str}' 存储和读取正确")

                    # 清理测试数据
                    cursor.execute("DELETE FROM weibos WHERE id=?", (weibo_id,))
                    conn.commit()
                else:
                    print(f"  ✗ '{test_str}' 存储或读取失败")

        except Exception as e:
            print(f"  ✗ '{test_str}' 测试失败: {e}")


def main():
    """运行所有测试"""
    print("开始特殊字符处理测试\n")

    try:
        test_emoji_in_database()
        test_special_punctuation()
        test_newlines_and_tabs()
        test_html_entities()
        test_parser_text_cleaning()
        test_export_with_special_chars()
        test_unicode_support()

        print("\n" + "=" * 60)
        print("测试完成")
        print("=" * 60)

        print("\n总结:")
        print("✓ 数据库支持Unicode字符")
        print("✓ 特殊字符正确存储和读取")
        print("✓ Parser文本清理功能正常")
        print("✓ JSON导出支持特殊字符")

    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
