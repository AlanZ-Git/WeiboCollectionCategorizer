"""
微博爬虫主程序入口
命令行接口(CLI)
"""
import argparse
import logging
import sys
import os

# 设置日志
def setup_logging(name: str = 'weibo'):
    """配置日志系统"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # 如果logger还没有handler,添加一个
    if not logger.handlers:
        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)

        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)

        logger.addHandler(console_handler)

    return logger

# 初始化日志
logger = setup_logging('weibo')

# 导入CLI命令
from cli.commands import (
    CLIContext,
    AddCommand,
    RunCommand,
    FavoritesCommand,
    StatusCommand,
    ExportCommand
)


def cmd_add(args):
    """
    添加任务命令

    用法: python main.py add <url> [选项]
    """
    with CLIContext(config_path=args.config) as ctx:
        cmd = AddCommand(ctx)
        return cmd.execute(
            url=args.url,
            task_type=args.type,
            notes=args.notes
        )


def cmd_run(args):
    """
    运行任务命令

    用法: python main.py run [选项]
    """
    with CLIContext(config_path=args.config) as ctx:
        cmd = RunCommand(ctx)
        return cmd.execute(
            ignore_status=args.ignore_status,
            overwrite_media=args.overwrite_media,
            batch_size=args.batch_size,
            delay=args.delay
        )


def cmd_favorites(args):
    """
    爬取收藏命令

    用法: python main.py favorites [选项]
    """
    with CLIContext(config_path=args.config) as ctx:
        cmd = FavoritesCommand(ctx)
        return cmd.execute(
            max_pages=args.max_pages,
            add_to_tasks=args.add_to_tasks
        )


def cmd_status(args):
    """
    状态查询命令

    用法: python main.py status [选项]
    """
    with CLIContext(config_path=args.config) as ctx:
        cmd = StatusCommand(ctx)
        return cmd.execute(detail=args.detail)


def cmd_export(args):
    """
    导出数据命令

    用法: python main.py export [选项]
    """
    with CLIContext(config_path=args.config) as ctx:
        cmd = ExportCommand(ctx)
        return cmd.execute(
            output_path=args.output,
            format=args.format,
            category=args.category,
            limit=args.limit
        )


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='微博收藏爬虫 v2.0 - 重构版',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 添加任务
  python main.py add https://weibo.com/123/456

  # 运行任务
  python main.py run

  # 爬取收藏
  python main.py favorites --max-pages 10 --add-to-tasks

  # 查看状态
  python main.py status --detail

  # 导出数据
  python main.py export --format csv --output weibos.csv
        """
    )

    # 全局选项
    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='配置文件路径 (默认: config/setting.json)'
    )

    # 子命令
    subparsers = parser.add_subparsers(
        dest='command',
        help='可用命令',
        metavar='COMMAND'
    )

    # ========== add 命令 ==========
    add_parser = subparsers.add_parser(
        'add',
        help='添加爬取任务'
    )
    add_parser.add_argument(
        'url',
        help='微博URL'
    )
    add_parser.add_argument(
        '--type',
        type=str,
        choices=['single', 'favorites'],
        default='single',
        help='任务类型 (默认: single)'
    )
    add_parser.add_argument(
        '--notes',
        type=str,
        default=None,
        help='任务备注'
    )

    # ========== run 命令 ==========
    run_parser = subparsers.add_parser(
        'run',
        help='运行待处理任务'
    )
    run_parser.add_argument(
        '--ignore-status',
        action='store_true',
        help='忽略任务状态,处理所有任务'
    )
    run_parser.add_argument(
        '--overwrite-media',
        action='store_true',
        help='覆盖已下载的媒体文件'
    )
    run_parser.add_argument(
        '--batch-size',
        type=int,
        default=10,
        help='批次大小 (默认: 10)'
    )
    run_parser.add_argument(
        '--delay',
        type=float,
        default=2.0,
        help='请求延迟秒数 (默认: 2.0)'
    )

    # ========== favorites 命令 ==========
    fav_parser = subparsers.add_parser(
        'favorites',
        help='爬取收藏微博'
    )
    fav_parser.add_argument(
        '--max-pages',
        type=int,
        default=5,
        help='最大爬取页数 (默认: 5)'
    )
    fav_parser.add_argument(
        '--add-to-tasks',
        action='store_true',
        help='添加到任务队列'
    )

    # ========== status 命令 ==========
    status_parser = subparsers.add_parser(
        'status',
        help='查看状态'
    )
    status_parser.add_argument(
        '--detail',
        action='store_true',
        help='显示详细信息'
    )

    # ========== export 命令 ==========
    export_parser = subparsers.add_parser(
        'export',
        help='导出数据'
    )
    export_parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='输出文件路径'
    )
    export_parser.add_argument(
        '--format',
        type=str,
        choices=['csv', 'json'],
        default='csv',
        help='导出格式 (默认: csv)'
    )
    export_parser.add_argument(
        '--category',
        type=str,
        default=None,
        help='按分类过滤'
    )
    export_parser.add_argument(
        '--limit',
        type=int,
        default=None,
        help='限制导出数量'
    )

    # 解析参数
    args = parser.parse_args()

    # 如果没有提供命令,显示帮助
    if not args.command:
        parser.print_help()
        return 0

    # 执行命令
    command_map = {
        'add': cmd_add,
        'run': cmd_run,
        'favorites': cmd_favorites,
        'status': cmd_status,
        'export': cmd_export,
    }

    command_func = command_map.get(args.command)
    if command_func:
        try:
            success = command_func(args)
            return 0 if success else 1
        except KeyboardInterrupt:
            logger.info("\n用户中断操作")
            return 130
        except Exception as e:
            logger.error(f"命令执行失败: {e}", exc_info=True)
            return 1
    else:
        logger.error(f"未知命令: {args.command}")
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
