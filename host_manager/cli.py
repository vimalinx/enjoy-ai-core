#!/usr/bin/env python3
"""
AI Agent 宿主机管理 CLI
- 统一的命令行接口
- 整合 LXC Manager, Log Sync, Observer
"""

import sys
import os
import argparse
import signal
import time
from pathlib import Path

# 添加当前目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from lxc_manager import LXCManager
from log_sync import LogSync
from observer import Observer


class AIManagerCLI:
    """AI Agent 管理命令行界面"""

    def __init__(self, container_name: str = "ai-agent"):
        self.container_name = container_name
        self.manager = LXCManager(container_name)

    def init(self, template: str = "ubuntu"):
        """初始化容器"""
        print("=" * 60)
        print("🚀 初始化 AI Agent 容器")
        print("=" * 60)
        print()

        # 检查 LXC
        if not self.manager.check_lxc_installed():
            print("❌ LXC 未安装")
            print()
            print("请先安装 LXC:")
            print("  sudo apt update")
            print("  sudo apt install -y lxc lxc-templates")
            return False

        print("✅ LXC 已安装")
        print()

        # 检查容器是否已存在
        is_running, status = self.manager.is_running()
        if is_running or status != "检查失败":
            print(f"⚠️  容器 {self.container_name} 已存在")
            print("如需重新创建，请先执行: python cli.py destroy")
            return False

        # 创建容器
        success, msg = self.manager.create_container(template)
        print(f"{'✅' if success else '❌'} {msg}")

        if success:
            print()
            print("下一步:")
            print(f"  1. 启动容器: python {sys.argv[0]} start")
            print(f"  2. 监控日志: python {sys.argv[0]} watch")

        return success

    def start(self):
        """启动容器"""
        print("=" * 60)
        print("🚀 启动 AI Agent")
        print("=" * 60)
        print()

        # 检查容器状态
        is_running, status = self.manager.is_running()
        if is_running:
            print(f"✅ 容器 {self.container_name} 已在运行")
            print()
            print("使用以下命令查看状态:")
            print(f"  python {sys.argv[0]} status")
            print(f"  python {sys.argv[0]} watch")
            return True

        # 启动容器
        success, msg = self.manager.start_container()
        print(f"{'✅' if success else '❌'} {msg}")

        if not success:
            return False

        print()
        print("💡 提示:")
        print(f"  - 查看状态: python {sys.argv[0]} status")
        print(f"  - 监控日志: python {sys.argv[0]} watch")
        print(f"  - 执行命令: python {sys.argv[0]} exec --cmd <command>")

        return True

    def stop(self):
        """停止容器"""
        print("=" * 60)
        print("⏸️  停止 AI Agent")
        print("=" * 60)
        print()

        success, msg = self.manager.stop_container()
        print(f"{'✅' if success else '❌'} {msg}")

        return success

    def status(self):
        """显示容器状态"""
        print("=" * 60)
        print("📊 容器状态")
        print("=" * 60)
        print()

        status = self.manager.get_status()

        if "error" in status:
            print(f"❌ {status['error']}")
            return False

        for key, value in status.items():
            print(f"  {key}: {value}")

        print()

        # 检查日志文件
        log_file = Path(f"logs/{self.container_name}_diary.jsonl")
        if log_file.exists():
            lines = len(log_file.read_text().split('\n')) if log_file.read_text() else 0
            print(f"  日志条目: {lines} 条")

        return True

    def execute(self, command: str):
        """在容器内执行命令"""
        print(f"📤 执行命令: {command}")
        print("-" * 60)

        success, stdout, stderr = self.manager.execute(command)

        if stdout:
            print(stdout)
        if stderr:
            print(f"错误: {stderr}", file=sys.stderr)

        print("-" * 60)
        print(f"{'✅ 成功' if success else '❌ 失败'}")

        return success

    def watch(self):
        """监控日志"""
        print("=" * 60)
        print("👁️  实时监控 AI Agent")
        print("=" * 60)
        print()

        # 启动日志同步
        sync = LogSync(self.container_name)

        # 启动观察者
        observer = Observer(f"logs/{self.container_name}_diary.jsonl")

        # 设置回调
        def on_new_entry(entry):
            observer.display_entry(entry)

        sync.on_new_entry(on_new_entry)

        print("🔄 开始同步和监控...")
        print("按 Ctrl+C 停止")
        print()

        try:
            sync.sync_loop(interval=0.5)
        except KeyboardInterrupt:
            print("\n⏸️  监控已停止")

    def snapshot(self, name: str):
        """创建快照"""
        print("=" * 60)
        print("📸 创建快照")
        print("=" * 60)
        print()

        success, msg = self.manager.create_snapshot(name)
        print(f"{'✅' if success else '❌'} {msg}")

        return success

    def restore(self, name: str):
        """恢复快照"""
        print("=" * 60)
        print("🔄 恢复快照")
        print("=" * 60)
        print()

        success, msg = self.manager.restore_snapshot(name)
        print(f"{'✅' if success else '❌'} {msg}")

        return success

    def list_snapshots(self):
        """列出快照"""
        print("=" * 60)
        print("📋 快照列表")
        print("=" * 60)
        print()

        snapshots = self.manager.list_snapshots()

        if not snapshots:
            print("（没有快照）")
        else:
            for i, snapshot in enumerate(snapshots, 1):
                print(f"  {i}. {snapshot}")

        print()
        return snapshots

    def destroy(self):
        """销毁容器"""
        print("=" * 60)
        print("🗑️  销毁容器")
        print("=" * 60)
        print()
        print("⚠️  警告：此操作将删除容器及其所有数据！")
        print()

        # 确认
        response = input("确定要销毁容器吗？(yes/no): ")
        if response.lower() != "yes":
            print("❌ 操作已取消")
            return False

        success, msg = self.manager.destroy()
        print(f"{'✅' if success else '❌'} {msg}")

        return success

    def shell(self):
        """进入容器 shell"""
        print("=" * 60)
        print("🐚 进入容器 Shell")
        print("=" * 60)
        print()
        print("输入 'exit' 退出")
        print()

        cmd = ["sudo", "lxc-attach", "-n", self.container_name]
        os.execvp("sudo", cmd)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="AI Agent 宿主机管理 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 初始化
  python cli.py init

  # 启动/停止
  python cli.py start
  python cli.py stop

  # 查看状态
  python cli.py status

  # 监控日志
  python cli.py watch

  # 执行命令
  python cli.py exec --cmd "ls -la /home/ai"

  # 快照管理
  python cli.py snapshot --name before_test
  python cli.py restore --name before_test
  python cli.py list-snapshots

  # 销毁容器
  python cli.py destroy
        """
    )

    parser.add_argument("--container", "-n", default="ai-agent", help="容器名称")

    subparsers = parser.add_subparsers(dest="command", help="命令")

    # init
    subparsers.add_parser("init", help="初始化容器")

    # start
    subparsers.add_parser("start", help="启动容器")

    # stop
    subparsers.add_parser("stop", help="停止容器")

    # status
    subparsers.add_parser("status", help="查看状态")

    # exec
    exec_parser = subparsers.add_parser("exec", help="执行命令")
    exec_parser.add_argument("--cmd", required=True, help="要执行的命令")

    # watch
    watch_parser = subparsers.add_parser("watch", help="监控日志")
    watch_parser.add_argument("--log-file", help="日志文件路径")

    # snapshot
    snapshot_parser = subparsers.add_parser("snapshot", help="创建快照")
    snapshot_parser.add_argument("--name", required=True, help="快照名称")

    # restore
    restore_parser = subparsers.add_parser("restore", help="恢复快照")
    restore_parser.add_argument("--name", required=True, help="快照名称")

    # list-snapshots
    subparsers.add_parser("list-snapshots", help="列出快照")

    # destroy
    subparsers.add_parser("destroy", help="销毁容器")

    # shell
    subparsers.add_parser("shell", help="进入容器 shell")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # 创建 CLI 实例
    cli = AIManagerCLI(args.container)

    # 执行命令
    command_func = getattr(cli, args.command.replace("-", "_"), None)
    if command_func:
        try:
            if args.command == "exec":
                command_func(args.cmd)
            elif args.command == "snapshot":
                command_func(args.name)
            elif args.command == "restore":
                command_func(args.name)
            else:
                command_func()
        except KeyboardInterrupt:
            print("\n⏸️  操作已中断")
    else:
        print(f"❌ 未知命令: {args.command}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
