#!/usr/bin/env python3
"""
LXC 容器管理器
- 创建/销毁容器
- 启动/停止容器
- 在容器内执行命令
- 快照/恢复
"""

import subprocess
import json
import time
from pathlib import Path
from typing import Optional, Tuple


class LXCManager:
    """LXC 容器管理器"""

    def __init__(self, container_name: str = "ai-agent"):
        self.container_name = container_name
        self.config_path = Path("config/container.conf")

    def check_lxc_installed(self) -> bool:
        """检查 LXC 是否已安装"""
        try:
            result = subprocess.run(
                ["which", "lxc-start"],
                capture_output=True
            )
            return result.returncode == 0
        except:
            return False

    def create_container(self, template: str = "ubuntu") -> Tuple[bool, str]:
        """创建新的 LXC 容器"""
        if not self.check_lxc_installed():
            return False, "LXC 未安装，请先运行: sudo apt install lxc lxc-templates"

        try:
            print(f"创建容器: {self.container_name} (模板: {template})")

            # 创建容器
            cmd = [
                "sudo",
                "lxc-create",
                "-n", self.container_name,
                "-t", template
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )

            if result.returncode != 0:
                return False, f"创建失败: {result.stderr}"

            # 配置容器
            success, msg = self._configure_container()
            if not success:
                return False, msg

            return True, f"容器 {self.container_name} 创建成功"

        except subprocess.TimeoutExpired:
            return False, "创建超时"
        except Exception as e:
            return False, f"创建错误: {str(e)}"

    def _configure_container(self) -> Tuple[bool, str]:
        """配置容器资源限制"""
        try:
            config_content = f"""# AI Agent 容器配置

# 网络配置
lxc.net.0.type = veth
lxc.net.0.link = lxcbr0
lxc.net.0.flags = up
lxc.net.0.hwaddr = 00:16:3e:xx:xx:xx

# 资源限制
lxc.cgroup.cpu.limit = 2
lxc.cgroup.memory.max = 2G
lxc.cgroup.memory.swap = 0

# 挂载点
lxc.mount.entry = /srv/ai_workspace workspace none bind,create=dir 0 0

# 安全设置（非特权容器）
lxc.idmap = u 0 100000 65536
lxc.idmap = g 0 100000 65536

# 自动启动
lxc.start.auto = 0
lxc.start.order = 100

# 终端设置
lxc.tty.max = 4
"""

            config_file = Path(f"/var/lib/lxc/{self.container_name}/config")
            config_file.write_text(config_content)

            return True, "配置完成"
        except Exception as e:
            return False, f"配置失败: {str(e)}"

    def start_container(self) -> Tuple[bool, str]:
        """启动容器"""
        try:
            # 检查是否已经在运行
            is_running, _ = self.is_running()
            if is_running:
                return True, "容器已在运行"

            print(f"启动容器: {self.container_name}")
            result = subprocess.run(
                ["sudo", "lxc-start", "-n", self.container_name, "-d"],
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                return False, f"启动失败: {result.stderr}"

            # 等待容器启动
            for _ in range(30):  # 等待最多30秒
                time.sleep(1)
                is_running, _ = self.is_running()
                if is_running:
                    return True, "容器已启动"

            return False, "启动超时"

        except Exception as e:
            return False, f"启动错误: {str(e)}"

    def stop_container(self) -> Tuple[bool, str]:
        """停止容器"""
        try:
            print(f"停止容器: {self.container_name}")
            result = subprocess.run(
                ["sudo", "lxc-stop", "-n", self.container_name],
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                return False, f"停止失败: {result.stderr}"

            return True, "容器已停止"

        except Exception as e:
            return False, f"停止错误: {str(e)}"

    def is_running(self) -> Tuple[bool, str]:
        """检查容器是否在运行"""
        try:
            result = subprocess.run(
                ["sudo", "lxc-info", "-n", self.container_name, "-s"],
                capture_output=True,
                text=True
            )

            if "RUNNING" in result.stdout:
                return True, "running"
            else:
                return False, "stopped"

        except Exception as e:
            return False, f"检查失败: {str(e)}"

    def execute(self, command: str) -> Tuple[bool, str, str]:
        """在容器内执行命令"""
        try:
            cmd = ["sudo", "lxc-attach", "-n", self.container_name, "--"] + command.split()
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )

            return result.returncode == 0, result.stdout, result.stderr

        except subprocess.TimeoutExpired:
            return False, "", "执行超时"
        except Exception as e:
            return False, "", f"执行错误: {str(e)}"

    def execute_interactive(self, command: str):
        """交互式执行命令（用于启动 agent）"""
        cmd = ["sudo", "lxc-attach", "-n", self.container_name, "--"] + command.split()
        subprocess.run(cmd)

    def copy_to_container(self, src: str, dst: str) -> Tuple[bool, str]:
        """复制文件到容器"""
        try:
            # 使用 lxc-attach 和 cat 来复制文件
            with open(src, 'rb') as f:
                content = f.read()

            # 创建目标目录
            dst_dir = str(Path(dst).parent)
            self.execute(f"mkdir -p {dst_dir}")

            # 写入文件
            cmd = f"cat > {dst}"
            success, stdout, stderr = self.execute_with_input(cmd, content)

            if success:
                return True, f"文件已复制: {src} -> {dst}"
            else:
                return False, f"复制失败: {stderr}"

        except Exception as e:
            return False, f"复制错误: {str(e)}"

    def execute_with_input(self, command: str, input_data: bytes) -> Tuple[bool, str, str]:
        """执行命令并提供输入"""
        try:
            cmd = ["sudo", "lxc-attach", "-n", self.container_name, "--"] + command.split()
            result = subprocess.run(
                cmd,
                input=input_data,
                capture_output=True
            )

            return result.returncode == 0, result.stdout.decode('utf-8', errors='ignore'), result.stderr.decode('utf-8', errors='ignore')

        except Exception as e:
            return False, "", f"执行错误: {str(e)}"

    def copy_from_container(self, src: str, dst: str) -> Tuple[bool, str]:
        """从容器复制文件"""
        try:
            # 使用 lxc-attach 和 cat 来读取文件
            success, stdout, stderr = self.execute(f"cat {src}")

            if success:
                Path(dst).parent.mkdir(parents=True, exist_ok=True)
                Path(dst).write_bytes(stdout.encode('utf-8'))
                return True, f"文件已复制: {src} -> {dst}"
            else:
                return False, f"读取失败: {stderr}"

        except Exception as e:
            return False, f"复制错误: {str(e)}"

    def get_status(self) -> dict:
        """获取容器状态"""
        try:
            result = subprocess.run(
                ["sudo", "lxc-info", "-n", self.container_name],
                capture_output=True,
                text=True
            )

            status = {}
            for line in result.stdout.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    status[key.strip()] = value.strip()

            return status

        except Exception as e:
            return {"error": str(e)}

    def create_snapshot(self, name: str) -> Tuple[bool, str]:
        """创建容器快照"""
        try:
            print(f"创建快照: {name}")

            # 先停止容器
            was_running, _ = self.is_running()
            if was_running:
                self.stop_container()
                time.sleep(2)

            # 使用 lxc-copy 创建快照
            result = subprocess.run([
                "sudo", "lxc-copy", "-n", self.container_name,
                "-N", f"{self.container_name}_{name}",
                "-B", "dir"
            ], capture_output=True, text=True)

            if result.returncode != 0:
                return False, f"快照失败: {result.stderr}"

            # 如果之前在运行，重新启动
            if was_running:
                self.start_container()

            return True, f"快照已创建: {name}"

        except Exception as e:
            return False, f"快照错误: {str(e)}"

    def restore_snapshot(self, name: str) -> Tuple[bool, str]:
        """恢复容器快照"""
        try:
            print(f"恢复快照: {name}")

            # 先停止并删除当前容器
            was_running, _ = self.is_running()
            if was_running:
                self.stop_container()
                time.sleep(2)

            # 删除当前容器
            subprocess.run([
                "sudo", "lxc-destroy", "-n", self.container_name, "-f"
            ], capture_output=True)

            # 从快照恢复
            result = subprocess.run([
                "sudo", "lxc-copy", "-n", f"{self.container_name}_{name}",
                "-N", self.container_name, "--destroy"
            ], capture_output=True, text=True)

            if result.returncode != 0:
                return False, f"恢复失败: {result.stderr}"

            # 如果之前在运行，重新启动
            if was_running:
                self.start_container()

            return True, f"快照已恢复: {name}"

        except Exception as e:
            return False, f"恢复错误: {str(e)}"

    def list_snapshots(self) -> list:
        """列出所有快照"""
        try:
            result = subprocess.run(
                ["sudo", "lxc-ls", "-f"],
                capture_output=True,
                text=True
            )

            snapshots = []
            for line in result.stdout.split('\n'):
                if self.container_name + '_' in line:
                    snapshots.append(line.strip())

            return snapshots

        except Exception as e:
            return []

    def destroy(self) -> Tuple[bool, str]:
        """销毁容器"""
        try:
            # 先停止容器
            self.stop_container()
            time.sleep(2)

            # 删除容器
            result = subprocess.run(
                ["sudo", "lxc-destroy", "-n", self.container_name, "-f"],
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                return False, f"销毁失败: {result.stderr}"

            return True, f"容器 {self.container_name} 已销毁"

        except Exception as e:
            return False, f"销毁错误: {str(e)}"


def main():
    """测试 LXC Manager"""
    import argparse

    parser = argparse.ArgumentParser(description="LXC 容器管理器")
    parser.add_argument("--container", "-n", default="ai-agent")
    parser.add_argument("command", choices=[
        "check", "create", "start", "stop", "status",
        "exec", "destroy"
    ])
    parser.add_argument("--cmd", help="命令（用于 exec）")

    args = parser.parse_args()

    manager = LXCManager(args.container)

    if args.command == "check":
        if manager.check_lxc_installed():
            print("✅ LXC 已安装")
        else:
            print("❌ LXC 未安装")

    elif args.command == "create":
        success, msg = manager.create_container()
        print(f"{'✅' if success else '❌'} {msg}")

    elif args.command == "start":
        success, msg = manager.start_container()
        print(f"{'✅' if success else '❌'} {msg}")

    elif args.command == "stop":
        success, msg = manager.stop_container()
        print(f"{'✅' if success else '❌'} {msg}")

    elif args.command == "status":
        status = manager.get_status()
        print(f"容器状态: {status}")

    elif args.command == "exec":
        if args.cmd:
            success, stdout, stderr = manager.execute(args.cmd)
            print(f"输出:\n{stdout}")
            if stderr:
                print(f"错误:\n{stderr}")

    elif args.command == "destroy":
        success, msg = manager.destroy()
        print(f"{'✅' if success else '❌'} {msg}")


if __name__ == "__main__":
    main()
