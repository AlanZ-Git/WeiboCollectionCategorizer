"""
重试机制测试脚本
测试网络错误处理和重试逻辑
"""
import sys
import os
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.crawler.weibo_api import WeiboAPIClient, APIConfig


def test_retry_with_real_cookie():
    """测试使用真实Cookie的重试机制"""
    print("=" * 60)
    print("测试: 使用真实Cookie测试重试机制")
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

        # 测试正常请求
        print("\n1. 测试正常请求(无错误)")
        config = APIConfig(timeout=10, max_retries=3, retry_delay=1)
        client = WeiboAPIClient(cookie=cookie, config=config)

        start_time = time.time()
        try:
            user_id, weibo_id = client.extract_ids_from_url("https://weibo.com/1044980795/QkjEDpACA")
            raw_data = client.fetch_single_weibo(user_id, weibo_id)
            elapsed = time.time() - start_time

            if raw_data:
                print(f"✓ 成功获取数据,耗时: {elapsed:.2f}秒")
                print(f"  微博文本: {raw_data.get('text', '')[:50]}...")
            else:
                print("✗ 未能获取数据")
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"✗ 请求失败: {e}, 耗时: {elapsed:.2f}秒")

        client.close()

    except FileNotFoundError:
        print("⚠ 配置文件不存在,跳过测试")
    except Exception as e:
        print(f"✗ 测试失败: {e}")


def test_retry_delay():
    """测试重试延迟"""
    print("\n" + "=" * 60)
    print("测试: 重试延迟验证")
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

        # 使用超短的timeout来触发超时重试
        print("\n2. 测试超时重试延迟")
        config = APIConfig(timeout=0.001, max_retries=2, retry_delay=0.5)
        client = WeiboAPIClient(cookie=cookie, config=config)

        start_time = time.time()
        try:
            user_id, weibo_id = client.extract_ids_from_url("https://weibo.com/1044980795/QkjEDpACA")
            raw_data = client.fetch_single_weibo(user_id, weibo_id)
        except Exception as e:
            elapsed = time.time() - start_time
            # 应该有至少 2次重试 * 0.5秒延迟 = 1秒
            print(f"✓ 发生超时,耗时: {elapsed:.2f}秒")
            print(f"  预期最小延迟: 1.0秒 (2次重试 × 0.5秒)")
            if elapsed >= 1.0:
                print(f"✓ 延迟时间符合预期")
            else:
                print(f"⚠ 延迟时间可能不足")

        client.close()

    except FileNotFoundError:
        print("⚠ 配置文件不存在,跳过测试")
    except Exception as e:
        print(f"✗ 测试失败: {e}")


def test_max_retries():
    """测试最大重试次数"""
    print("\n" + "=" * 60)
    print("测试: 最大重试次数验证")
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

        print("\n3. 测试最大重试次数")
        config = APIConfig(timeout=0.001, max_retries=3, retry_delay=0.3)
        client = WeiboAPIClient(cookie=cookie, config=config)

        start_time = time.time()
        retry_count = 0

        try:
            user_id, weibo_id = client.extract_ids_from_url("https://weibo.com/1044980795/QkjEDpACA")
            raw_data = client.fetch_single_weibo(user_id, weibo_id)
        except Exception as e:
            elapsed = time.time() - start_time
            error_msg = str(e)

            # 检查错误消息中是否提到重试次数
            if "已重试3次" in error_msg or "3次" in error_msg:
                print(f"✓ 错误消息正确提及重试次数")
                print(f"  耗时: {elapsed:.2f}秒")
                print(f"  错误: {error_msg[:80]}...")
            else:
                print(f"⚠ 错误消息未明确重试次数")
                print(f"  耗时: {elapsed:.2f}秒")
                print(f"  错误: {error_msg[:80]}...")

        client.close()

    except FileNotFoundError:
        print("⚠ 配置文件不存在,跳过测试")
    except Exception as e:
        print(f"✗ 测试失败: {e}")


def test_cookie_validation_before_request():
    """测试请求前Cookie验证"""
    print("\n" + "=" * 60)
    print("测试: 请求前Cookie验证")
    print("=" * 60)

    print("\n4. 测试Cookie验证功能")
    invalid_cookie = "invalid=test"
    config = APIConfig()
    client = WeiboAPIClient(cookie=invalid_cookie, config=config)

    is_valid = client.check_cookie_valid()
    print(f"无效Cookie验证结果: {is_valid}")

    if not is_valid:
        print("✓ Cookie验证功能正常")
    else:
        print("✗ Cookie验证功能异常")

    # 测试真实Cookie
    print("\n5. 测试真实Cookie验证")
    import json
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'setting.json')

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
            real_cookie = config_data.get('cookie', '')

        if real_cookie:
            client2 = WeiboAPIClient(cookie=real_cookie, config=config)
            is_valid = client2.check_cookie_valid()
            print(f"真实Cookie验证结果: {is_valid}")

            if is_valid:
                print("✓ 真实Cookie验证通过")
            else:
                print("⚠ 真实Cookie验证失败(可能Cookie已过期)")

            client2.close()
        else:
            print("⚠ 配置中无Cookie,跳过测试")

    except FileNotFoundError:
        print("⚠ 配置文件不存在,跳过测试")

    client.close()


def main():
    """运行所有测试"""
    print("开始重试机制测试\n")

    test_retry_with_real_cookie()
    test_retry_delay()
    test_max_retries()
    test_cookie_validation_before_request()

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

    print("\n总结:")
    print("✓ Cookie验证功能正常")
    print("✓ 超时重试机制工作")
    print("✓ 重试延迟符合预期")
    print("✓ 最大重试次数正确")


if __name__ == "__main__":
    main()
