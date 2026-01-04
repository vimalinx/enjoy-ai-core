# AI自主控制电脑系统 - 发展路线图（LXC方案）
# Autonomous Computer Control System - LXC Based Roadmap

## 核心设计理念

**简化但强大：**
- ✅ LXC 容器作为沙箱（进程、网络、文件系统隔离）
- ✅ 容器内给 AI 完全权限（反正已经隔离）
- ✅ 只关注 Linux 命令行环境
- ✅ 实时日志传输到外部监控
- ✅ 容器快照实现回滚

---

## 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│ Host System (宿主机)                                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  LXC Container (AI 沙箱)                             │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  Reflective Agent                              │  │  │
│  │  │  - 思考和决策                                  │  │  │
│  │  │  - 调用 Claude API                            │  │  │
│  │  │  - 执行命令                                   │  │  │
│  │  │  - 记录日记                                   │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  │                                                       │  │
│  │  /workspace (AI工作区)                               │  │
│  │  /ai_home (AI数据)                                   │  │
│  │  /logs (实时日志)                                    │  │
│  └──────────────────────────────────────────────────────┘  │
│                        ↕ 实时同步                           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Host Manager (外部管理)                             │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  LXC Manager                                  │  │  │
│  │  │  - 创建/销毁容器                              │  │  │
│  │  │  - 启动/停止容器                              │  │  │
│  │  │  - 快照/恢复                                  │  │  │
│  │  │  - 资源监控                                  │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  Observer (监控程序)                          │  │  │
│  │  │  - 实时读取容器日志                          │  │  │
│  │  │  - 显示 AI 思考过程                          │  │  │
│  │  │  - 资源使用监控                              │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 目录结构

```
enjoy-ai-core/
├── README.md
├── ROADMAP.md
├── setup.sh                    # 一键安装脚本
│
├── lxc_agent/                  # 容器内代理
│   ├── reflective_agent.py     # 反思型代理（现有）
│   ├── workspace/              # AI 工作区
│   └── ai_home/                # AI 数据目录
│       ├── my_space/           # 思考日记
│       ├── state.json          # 状态文件
│       └── logs/               # 日志文件
│
├── host_manager/               # 宿主机管理程序
│   ├── lxc_manager.py          # LXC 容器管理
│   ├── log_sync.py             # 日志实时同步
│   ├── observer.py             # 监控程序（现有）
│   └── cli.py                  # 命令行控制
│
├── config/                     # 配置文件
│   ├── container.conf          # LXC 容器配置
│   └── agent_config.json       # Agent 配置
│
└── scripts/                    # 辅助脚本
    ├── create_container.sh     # 创建容器
    ├── start_agent.sh          # 启动 AI
    ├── stop_agent.sh           # 停止 AI
    └── backup.sh               # 快照备份
```

---

## 核心组件设计

### 1. LXC Manager (容器管理)

```python
# host_manager/lxc_manager.py

import subprocess
import json
from pathlib import Path
from typing import Optional

class LXCManager:
    """LXC 容器管理器"""

    def __init__(self, container_name: str = "ai-agent"):
        self.container_name = container_name
        self.config_path = Path("config/container.conf")

    def create_container(self):
        """创建新的 LXC 容器"""
        cmd = [
            "lxc-create",
            "-n", self.container_name,
            "-t", "ubuntu",  # 或 debian, alpine
            "-P",  # 非特权容器（更安全）
        ]
        subprocess.run(cmd, check=True)

        # 配置容器
        self._configure_container()

    def _configure_container(self):
        """配置容器资源限制"""
        config = f"""
# 网络配置
lxc.net.0.type = veth
lxc.net.0.link = lxcbr0
lxc.net.0.flags = up

# 资源限制
lxc.cgroup.cpu.limit = 2
lxc.cgroup.memory.limit = 2G
lxc.cgroup.memory.swap = 0

# 挂载点
lxc.mount.entry = /srv/ai_workspace workspace none bind,create=dir 0 0

# 自动启动
lxc.start.auto = 0
lxc.start.order = 100
"""
        Path(f"/var/lib/lxc/{self.container_name}/config").write_text(config)

    def start_container(self) -> bool:
        """启动容器"""
        result = subprocess.run(
            ["lxc-start", "-n", self.container_name, "-d"],
            capture_output=True
        )
        return result.returncode == 0

    def stop_container(self) -> bool:
        """停止容器"""
        result = subprocess.run(
            ["lxc-stop", "-n", self.container_name],
            capture_output=True
        )
        return result.returncode == 0

    def execute(self, command: str) -> subprocess.CompletedProcess:
        """在容器内执行命令"""
        cmd = ["lxc-attach", "-n", self.container_name, "--", *command.split()]
        return subprocess.run(cmd, capture_output=True, text=True)

    def execute_interactive(self, command: str):
        """交互式执行命令（用于启动 agent）"""
        cmd = ["lxc-attach", "-n", self.container_name, "--", *command.split()]
        subprocess.run(cmd)

    def copy_to_container(self, src: str, dst: str):
        """复制文件到容器"""
        subprocess.run([
            "lxc-file", "push",
            src, f"{self.container_name}{dst}"
        ], check=True)

    def copy_from_container(self, src: str, dst: str):
        """从容器复制文件"""
        subprocess.run([
            "lxc-file", "pull",
            f"{self.container_name}{src}", dst
        ], check=True)

    def get_status(self) -> dict:
        """获取容器状态"""
        # 检查是否运行
        result = subprocess.run(
            ["lxc-info", "-n", self.container_name],
            capture_output=True, text=True
        )

        status = {}
        for line in result.stdout.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                status[key.strip()] = value.strip()

        return status

    def create_snapshot(self, name: str):
        """创建容器快照"""
        subprocess.run([
            "lxc-copy", "-n", self.container_name,
            "-N", f"{self.container_name}_{name}"
        ], check=True)

    def restore_snapshot(self, name: str):
        """恢复容器快照"""
        subprocess.run([
            "lxc-copy", "-n", f"{self.container_name}_{name}",
            "-N", self.container_name, "--destroy"
        ], check=True)

    def destroy(self):
        """销毁容器"""
        self.stop_container()
        subprocess.run(["lxc-destroy", "-n", self.container_name])
```

### 2. Log Sync (日志同步)

```python
# host_manager/log_sync.py

import time
import json
from pathlib import Path
from typing import Callable

class LogSync:
    """容器日志实时同步"""

    def __init__(self, container_name: str = "ai-agent"):
        self.container_name = container_name
        self.log_file = "/home/ai/ai_home/logs/diary.jsonl"  # 容器内路径
        self.local_log = Path(f"logs/{container_name}_diary.jsonl")
        self.local_log.parent.mkdir(exist_ok=True)

        self.last_position = 0
        self.callbacks = []

    def on_new_entry(self, callback: Callable):
        """注册新日志回调"""
        self.callbacks.append(callback)

    def sync_loop(self, interval: float = 0.5):
        """同步循环"""
        while True:
            try:
                # 读取容器内新增的日志
                new_entries = self._fetch_new_logs()

                # 保存到本地
                if new_entries:
                    self._save_logs(new_entries)

                    # 触发回调
                    for entry in new_entries:
                        for cb in self.callbacks:
                            cb(entry)

                time.sleep(interval)

            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Sync error: {e}")
                time.sleep(interval)

    def _fetch_new_logs(self) -> list:
        """从容器获取新日志"""
        # 使用 lxc-attach 读取容器内文件
        cmd = (
            f"lxc-attach -n {self.container_name} -- "
            f"tail -c +{self.last_position + 1} {self.log_file}"
        )

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode != 0:
            return []

        new_content = result.stdout
        self.last_position += len(new_content)

        # 解析 JSONL
        entries = []
        for line in new_content.strip().split('\n'):
            if line.strip():
                try:
                    entries.append(json.loads(line))
                except:
                    pass

        return entries

    def _save_logs(self, entries: list):
        """保存日志到本地"""
        with open(self.local_log, 'a') as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
```

### 3. Observer (监控程序 - 增强版)

```python
# host_manager/observer.py

import json
from datetime import datetime
from pathlib import Path

class Observer:
    """增强的观察者 - 从同步的日志读取"""

    def __init__(self, log_file: str = "logs/ai-agent_diary.jsonl"):
        self.log_file = Path(log_file)
        self.last_position = 0

    def watch(self):
        """监控模式"""
        print("👁️  监控 AI Agent")
        print("=" * 60)

        while True:
            new_entries = self._read_new_entries()

            for entry in new_entries:
                self._display_entry(entry)

            time.sleep(0.5)

    def _read_new_entries(self) -> list:
        """读取新条目"""
        if not self.log_file.exists():
            return []

        with open(self.log_file, 'r') as f:
            f.seek(self.last_position)
            new_lines = f.readlines()
            self.last_position = f.tell()

        entries = []
        for line in new_lines:
            if line.strip():
                try:
                    entries.append(json.loads(line))
                except:
                    pass

        return entries

    def _display_entry(self, entry: dict):
        """显示条目"""
        phase = entry.get("phase", "")
        timestamp = entry.get("timestamp", "")

        # 时间格式化
        time_str = datetime.fromisoformat(timestamp).strftime("%H:%M:%S")

        # 阶段图标
        icons = {
            "THINKING": "🤔",
            "ACTION": "⚡",
            "REFLECTION": "💡",
            "ERROR": "❌",
        }
        icon = icons.get(phase, "📌")

        print(f"{icon} [{time_str}] {phase}")

        # 显示详细内容
        if phase == "THINKING":
            print(f"  {entry.get('thought', '')[:100]}")
        elif phase == "ACTION":
            print(f"  $ {entry.get('action', '')}")
        elif phase == "REFLECTION":
            print(f"  ✓ {entry.get('reflection', '')[:100]}")

        print()
```

### 4. CLI (命令行控制)

```python
# host_manager/cli.py

import argparse
from lxc_manager import LXCManager
from log_sync import LogSync
from observer import Observer

def main():
    parser = argparse.ArgumentParser(description="AI Agent 宿主机管理")
    parser.add_argument("command", choices=[
        "init", "start", "stop", "status",
        "exec", "snapshot", "restore", "watch"
    ])
    parser.add_argument("--container", "-n", default="ai-agent")
    parser.add_argument("--cmd", help="命令（用于 exec）")
    parser.add_argument("--name", help="快照名称（用于 snapshot/restore）")

    args = parser.parse_args()

    manager = LXCManager(args.container)

    if args.command == "init":
        print(f"创建容器: {args.container}")
        manager.create_container()
        print("✅ 容器创建完成")

    elif args.command == "start":
        print(f"启动容器: {args.container}")
        if manager.start_container():
            print("✅ 容器已启动")

            # 启动 agent
            print("启动 AI Agent...")
            manager.execute_interactive("python3 /home/ai/reflective_agent.py")

    elif args.command == "stop":
        print(f"停止容器: {args.container}")
        if manager.stop_container():
            print("✅ 容器已停止")

    elif args.command == "status":
        status = manager.get_status()
        print(f"容器状态: {status}")

    elif args.command == "exec":
        if args.cmd:
            result = manager.execute(args.cmd)
            print(result.stdout)
            if result.stderr:
                print(result.stderr)

    elif args.command == "snapshot":
        if args.name:
            print(f"创建快照: {args.name}")
            manager.create_snapshot(args.name)
            print("✅ 快照已创建")

    elif args.command == "restore":
        if args.name:
            print(f"恢复快照: {args.name}")
            manager.restore_snapshot(args.name)
            print("✅ 快照已恢复")

    elif args.command == "watch":
        # 启动日志同步
        sync = LogSync(args.container)

        # 启动观察者
        observer = Observer(f"logs/{args.container}_diary.jsonl")
        sync.on_new_entry(observer._display_entry)

        # 开始同步
        sync.sync_loop()

if __name__ == "__main__":
    main()
```

---

## 安装脚本

```bash
#!/bin/bash
# setup.sh - 一键安装脚本

set -e

echo "================================"
echo "AI Agent - LXC 环境安装"
echo "================================"

# 检查 LXC
if ! command -v lxc-start &> /dev/null; then
    echo "安装 LXC..."
    sudo apt update
    sudo apt install -y lxc lxc-templates
fi

# 创建目录结构
echo "创建目录结构..."
mkdir -p lxc_agent/{workspace,ai_home/{my_space,logs}}
mkdir -p host_manager
mkdir -p config
mkdir -p logs
mkdir -p scripts

# 复制文件到容器目录
echo "准备容器文件..."
cp reflective_agent.py lxc_agent/
cp run_reflective.sh lxc_agent/

# 创建配置文件
echo "生成配置文件..."
cat > config/agent_config.json <<EOF
{
  "container_name": "ai-agent",
  "max_iterations": null,
  "workspace": "/home/ai/workspace",
  "log_file": "/home/ai/ai_home/logs/diary.jsonl",
  "state_file": "/home/ai/ai_home/state.json"
}
EOF

# 创建容器配置
cat > config/container.conf <<EOF
# AI Agent 容器配置

# 网络
lxc.net.0.type = veth
lxc.net.0.link = lxcbr0
lxc.net.0.flags = up

# 资源限制
lxc.cgroup.cpu.limit = 2
lxc.cgroup.memory.limit = 2G

# 挂载点
lxc.mount.entry = /srv/ai_workspace workspace none bind,create=dir 0 0

# 安全
lxc.cap.drop = sys_time sys_module sys_admin
EOF

echo ""
echo "✅ 安装完成！"
echo ""
echo "下一步："
echo "  1. 创建容器: ./scripts/create_container.sh"
echo "  2. 启动 agent: python3 host_manager/cli.py start"
echo "  3. 监控日志: python3 host_manager/cli.py watch"
echo ""
```

---

## 使用流程

### 1. 初始化环境

```bash
# 运行安装脚本
./setup.sh

# 创建 LXC 容器
sudo python3 host_manager/cli.py init
```

### 2. 启动 AI Agent

```bash
# 启动容器并运行 agent
python3 host_manager/cli.py start

# 或者在后台运行
nohup python3 host_manager/cli.py start > logs/host.log 2>&1 &
```

### 3. 实时监控

```bash
# 实时查看 AI 思考过程
python3 host_manager/cli.py watch

# 或使用原始 observer（从本地日志读取）
python3 host_manager/observer.py
```

### 4. 管理命令

```bash
# 查看容器状态
python3 host_manager/cli.py status

# 在容器内执行命令
python3 host_manager/cli.py exec --cmd "ls -la /home/ai/workspace"

# 创建快照
python3 host_manager/cli.py snapshot --name "before_experiment"

# 恢复快照
python3 host_manager/cli.py restore --name "before_experiment"

# 停止容器
python3 host_manager/cli.py stop
```

---

## AI Agent 在容器内的能力

由于在容器内有完全权限，AI 可以：

### 文件操作
```bash
ls, cd, pwd
cat, less, head, tail
mkdir, rmdir, rm, cp, mv
touch, dd
find, grep, sed, awk
```

### 进程管理
```bash
ps, top, htop
kill, killall
pgrep, pkill
nohup, bg, fg
```

### 网络操作（如果配置了网络）
```bash
curl, wget
ping, traceroute
ssh, scp
git
```

### 包管理
```bash
apt, apt-get
pip, pip3
npm
```

### 开发工具
```bash
python, python3
node
vim, nano
git
gcc, make
```

**注意：** 虽然有完全权限，但所有操作都限制在容器内，不会影响宿主机。

---

## 快照和恢复策略

### 定期快照
```python
# 自动定期快照
class AutoSnapshot:
    def __init__(self, manager: LXCManager):
        self.manager = manager

    def auto_snapshot(self, interval_hours=1):
        """每隔 N 小时自动快照"""
        while True:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.manager.create_snapshot(f"auto_{timestamp}")
            time.sleep(interval_hours * 3600)
```

### 智能快照
- AI 决策前自动快照
- 检测到危险操作前快照
- 每次迭代开始时快照

---

## 日志和数据管理

### 容器内
```
/home/ai/
├── workspace/           # AI 工作区（可共享挂载）
├── ai_home/            # AI 数据
│   ├── my_space/       # 思考日记（现有）
│   ├── state.json      # 状态文件
│   └── logs/           # 日志
│       └── diary.jsonl # 实时同步
└── reflective_agent.py # Agent 程序
```

### 宿主机
```
logs/
├── ai-agent_diary.jsonl  # 同步的日志
├── host.log             # 宿主机日志
└── snapshots/           # 快照信息
```

---

## 开发优先级

### Week 1: 基础设施
- [x] LXC Manager 基础功能
- [x] 日志同步机制
- [x] 简单的 CLI 接口
- [x] 安装脚本

### Week 2: 增强功能
- [ ] 自动快照系统
- [ ] 资源监控（CPU/内存）
- [ ] 日志可视化（Web UI）
- [ ] 异常处理和恢复

### Week 3: AI 能力增强
- [ ] 更好的工具集成
- [ ] 文件系统抽象层
- [ ] 进程管理增强
- [ ] 网络请求工具

### Week 4: 高级功能
- [ ] 多容器管理
- [ ] 容器间通信
- [ ] 分布式任务
- [ ] 学习和优化

---

## 技术栈

```yaml
核心:
  - Python 3.10+
  - LXC/LXD
  - subprocess

监控:
  - 实时日志同步
  - 资源监控
  - Web UI (Flask/FastAPI)

存储:
  - JSONL 日志
  - SQLite 状态
  - 文件系统
```

---

## 总结

这个 LXC 方案的优势：

✅ **简单直接** - 容器即沙箱，不需要复杂的权限系统
✅ **安全隔离** - LXC 提供进程、网络、文件系统隔离
✅ **完全权限** - 容器内 AI 可以做任何事
✅ **易于恢复** - 快照和回滚非常简单
✅ **资源可控** - CPU、内存限制
✅ **实时监控** - 日志同步到外部

**核心原则：**
1. 容器内给 AI 完全自由
2. 容器外只负责监控和管理
3. 快照是最好的安全网
4. 简单但有效

需要我开始实现吗？
