"""
错误处理测试脚本
测试各种边界情况和错误场景
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.crawler.weibo_api import WeiboAPIClient, APIConfig


def test_invalid_cookie():
    """测试Cookie失效场景"""
    print("=" * 60)
    print("测试1: Cookie失效场景")
    print("=" * 60)

    # 使用一个无效的Cookie
    invalid_cookie = "invalid_cookie=test_value"

    config = APIConfig(timeout=10, max_retries=2)
    client = WeiboAPIClient(cookie=invalid_cookie, config=config)

    # 测试Cookie验证
    print("\n1.1 检查Cookie有效性...")
    is_valid = client.check_cookie_valid()
    print(f"Cookie有效: {is_valid}")

    if not is_valid:
        print("✓ 正确识别Cookie无效")
    else:
        print("✗ 未能识别Cookie无效")

    # 测试使用无效Cookie获取微博
    print("\n1.2 尝试使用无效Cookie获取微博...")
    test_url = "https://weibo.com/1044980795/QkjEDpACA"

    try:
        user_id, weibo_id = client.extract_ids_from_url(test_url)
        print(f"提取ID: user_id={user_id}, weibo_id={weibo_id}")

        raw_data = client.fetch_single_weibo(user_id, weibo_id)
        if raw_data:
            print("✗ 意外成功获取数据(Cookie应该无效)")
        else:
            print("✓ 正确返回None")
    except Exception as e:
        print(f"✓ 正确抛出异常: {str(e)[:100]}")

    client.close()


def test_network_timeout():
    """测试网络超时场景"""
    print("\n" + "=" * 60)
    print("测试2: 网络超时场景")
    print("=" * 60)

    # 读取真实Cookie
    import json
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'setting.json')

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
            cookie = config_data.get('cookie', '')

        if not cookie:
            print("⚠ Cookie未配置,跳过测试")
            return

        # 使用极短的超时时间模拟网络超时
        config = APIConfig(timeout=0.001, max_retries=2)  # 1ms超时
        client = WeiboAPIClient(cookie=cookie, config=config)

        print("\n2.1 尝试使用极短超时时间获取微博...")
        test_url = "https://weibo.com/1044980795/QkjEDpACA"

        try:
            user_id, weibo_id = client.extract_ids_from_url(test_url)
            raw_data = client.fetch_single_weibo(user_id, weibo_id)
            print("✗ 未发生超时(可能网络太快)")
        except Exception as e:
            error_msg = str(e).lower()
            if 'timeout' in error_msg or 'timed out' in error_msg:
                print(f"✓ 正确处理超时: {str(e)[:80]}")
            else:
                print(f"⚠ 其他错误: {str(e)[:80]}")

        client.close()

    except FileNotFoundError:
        print("⚠ 配置文件不存在,跳过测试")
    except Exception as e:
        print(f"✗ 测试失败: {e}")


def test_nonexistent_weibo():
    """测试不存在的微博"""
    print("\n" + "=" * 60)
    print("测试3: 微博不存在场景")
    print("=" * 60)

    import json
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'setting.json')

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
            cookie = config_data.get('cookie', '')

        if not cookie:
            print("⚠ Cookie未配置,跳过测试")
            return

        config = APIConfig(timeout=10, max_retries=2)
        client = WeiboAPIClient(cookie=cookie, config=config)

        # 使用一个不存在的微博ID
        print("\n3.1 尝试获取不存在的微博...")
        test_url = "https://weibo.com/1234567890/XXXXXXXXX"

        try:
            user_id, weibo_id = client.extract_ids_from_url(test_url)
            print(f"提取ID: user_id={user_id}, weibo_id={weibo_id}")

            raw_data = client.fetch_single_weibo(user_id, weibo_id)
            if raw_data:
                print("✗ 意外获取到数据")
            else:
                print("✓ 正确返回None")

        except Exception as e:
            # 某些情况下可能抛出异常
            print(f"✓ 正确抛出异常或返回None: {str(e)[:80]}")

        client.close()

    except FileNotFoundError:
        print("⚠ 配置文件不存在,跳过测试")
    except Exception as e:
        print(f"✗ 测试失败: {e}")


def test_malformed_url():
    """测试格式错误的URL"""
    print("\n" + "=" * 60)
    print("测试4: URL格式错误场景")
    print("=" * 60)

    config = APIConfig()
    client = WeiboAPIClient(cookie="test", config=config)

    malformed_urls = [
        "https://example.com/not/weibo",
        "invalid_url",
        "https://weibo.com/invalid",
        "",
    ]

    print("\n4.1 测试各种错误URL...")
    for url in malformed_urls:
        user_id, weibo_id = client.extract_ids_from_url(url)
        if user_id is None and weibo_id is None:
            print(f"✓ 正确识别无效URL: {url}")
        else:
            print(f"✗ 意外解析出ID: {url} -> {user_id}, {weibo_id}")

    client.close()


def main():
    """运行所有测试"""
    print("开始错误处理测试\n")

    # 运行测试
    test_invalid_cookie()
    test_network_timeout()
    test_nonexistent_weibo()
    test_malformed_url()

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    main()
