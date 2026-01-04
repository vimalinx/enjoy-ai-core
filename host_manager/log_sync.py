#!/usr/bin/env python3
"""
日志同步模块
- 从 LXC 容器实时读取日志
- 保存到宿主机
- 触发监控回调
"""

import time
import json
import subprocess
from pathlib import Path
from typing import Callable, List, Dict


class LogSync:
    """容器日志实时同步"""

    def __init__(self, container_name: str = "ai-agent",
                 log_file: str = "/home/ai/ai_home/logs/diary.jsonl"):
        self.container_name = container_name
        self.log_file = log_file  # 容器内路径
        self.local_log = Path(f"logs/{container_name}_diary.jsonl")
        self.local_log.parent.mkdir(exist_ok=True)

        self.last_position = 0
        self.callbacks = []
        self.running = False

    def on_new_entry(self, callback: Callable[[dict], None]):
        """注册新日志回调"""
        self.callbacks.append(callback)

    def _fetch_new_logs(self) -> List[Dict]:
        """从容器获取新日志"""
        try:
            # 使用 lxc-attach 读取容器内文件的新内容
            # tail -c +N 从第 N 个字节开始读取
            cmd = (
                f"sudo lxc-attach -n {self.container_name} -- "
                f"bash -c 'if [ -f {self.log_file} ]; then tail -c +{self.last_position + 1} {self.log_file}; fi'"
            )

            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode != 0:
                return []

            new_content = result.stdout
            self.last_position += len(new_content.encode('utf-8'))

            # 解析 JSONL
            entries = []
            for line in new_content.strip().split('\n'):
                if line.strip():
                    try:
                        entry = json.loads(line)
                        entries.append(entry)
                    except json.JSONDecodeError:
                        pass

            return entries

        except subprocess.TimeoutExpired:
            return []
        except Exception as e:
            print(f"获取日志错误: {e}")
            return []

    def _save_logs(self, entries: List[Dict]):
        """保存日志到本地"""
        try:
            with open(self.local_log, 'a', encoding='utf-8') as f:
                for entry in entries:
                    f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        except Exception as e:
            print(f"保存日志错误: {e}")

    def _trigger_callbacks(self, entries: List[Dict]):
        """触发所有回调"""
        for entry in entries:
            for callback in self.callbacks:
                try:
                    callback(entry)
                except Exception as e:
                    print(f"回调错误: {e}")

    def sync_loop(self, interval: float = 0.5):
        """同步循环"""
        self.running = True
        print(f"🔄 开始同步日志 (容器: {self.container_name})")
        print(f"   容器内: {self.log_file}")
        print(f"   本地: {self.local_log}")
        print()

        try:
            while self.running:
                # 读取容器内新增的日志
                new_entries = self._fetch_new_logs()

                # 保存到本地
                if new_entries:
                    self._save_logs(new_entries)
                    self._trigger_callbacks(new_entries)

                time.sleep(interval)

        except KeyboardInterrupt:
            print("\n⏸️  同步已停止")
        finally:
            self.running = False

    def sync_once(self) -> List[Dict]:
        """单次同步（用于测试）"""
        new_entries = self._fetch_new_logs()
        if new_entries:
            self._save_logs(new_entries)
            self._trigger_callbacks(new_entries)
        return new_entries

    def stop(self):
        """停止同步"""
        self.running = False


class ReplayReader:
    """回放日志读取器"""

    def __init__(self, log_file: str = None):
        if log_file is None:
            # 默认读取最新的日志文件
            logs_dir = Path("logs")
            if logs_dir.exists():
                log_files = list(logs_dir.glob("*_diary.jsonl"))
                if log_files:
                    log_file = str(max(log_files, key=lambda p: p.stat().st_mtime))

        self.log_file = Path(log_file) if log_file else None

    def read_all(self) -> List[Dict]:
        """读取所有日志"""
        if not self.log_file or not self.log_file.exists():
            return []

        entries = []
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        try:
                            entries.append(json.loads(line))
                        except:
                            pass
        except Exception as e:
            print(f"读取错误: {e}")

        return entries

    def read_recent(self, limit: int = 10) -> List[Dict]:
        """读取最近的日志"""
        all_entries = self.read_all()
        return all_entries[-limit:] if all_entries else []

    def display_entries(self, entries: List[Dict]):
        """显示日志条目"""
        from datetime import datetime

        for entry in entries:
            phase = entry.get("phase", "UNKNOWN")
            timestamp = entry.get("timestamp", "")

            # 时间格式化
            try:
                if timestamp:
                    time_str = datetime.fromisoformat(timestamp).strftime("%H:%M:%S")
                else:
                    time_str = "--:--:--"
            except:
                time_str = timestamp

            # 阶段图标
            icons = {
                "SYSTEM_START": "🚀",
                "ITERATION_START": "📍",
                "PROMPT_GENERATED": "📝",
                "THINKING": "🤔",
                "ACTION": "⚡",
                "REFLECTION": "💡",
                "NEXT_GOAL": "🎯",
                "RESPONSE_RECEIVED": "📨",
                "ITERATION_END": "✅",
                "ERROR": "❌",
                "SYSTEM_STOP": "👋",
            }
            icon = icons.get(phase, "📌")

            print(f"{icon} [{time_str}] {phase}")

            # 显示详细内容
            if phase == "THINKING":
                thought = entry.get("thought", "")
                if thought:
                    print(f"  💭 {thought[:100]}...")
            elif phase == "ACTION":
                action = entry.get("action", "")
                if action:
                    print(f"  $ {action[:100]}")
            elif phase == "REFLECTION":
                reflection = entry.get("reflection", "")
                if reflection:
                    print(f"  ✓ {reflection[:100]}")
            elif phase == "ERROR":
                summary = entry.get("summary", "")
                if summary:
                    print(f"  ❌ {summary}")

            print()


def main():
    """测试日志同步"""
    import argparse

    parser = argparse.ArgumentParser(description="日志同步测试")
    parser.add_argument("command", choices=["sync", "replay", "test"])
    parser.add_argument("--container", "-n", default="ai-agent")
    parser.add_argument("--log-file", help="日志文件路径（用于 replay）")
    parser.add_argument("--limit", "-l", type=int, default=10, help="显示条数")

    args = parser.parse_args()

    if args.command == "sync":
        # 启动同步
        sync = LogSync(args.container)

        # 添加简单的回调
        def callback(entry):
            phase = entry.get("phase", "")
            print(f"[{phase}] {entry.get('summary', '')[:50]}")

        sync.on_new_entry(callback)
        sync.sync_loop()

    elif args.command == "replay":
        # 回放日志
        reader = ReplayReader(args.log_file)
        entries = reader.read_recent(args.limit)
        reader.display_entries(entries)

    elif args.command == "test":
        # 测试单次同步
        sync = LogSync(args.container)
        entries = sync.sync_once()
        print(f"✅ 获取到 {len(entries)} 条新日志")

        if entries:
            print("\n最新日志:")
            for entry in entries[-3:]:
                print(f"  [{entry.get('phase')}] {entry.get('summary', '')[:50]}")


if __name__ == "__main__":
    main()
