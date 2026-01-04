#!/usr/bin/env python3
"""
增强的观察者程序
- 实时显示 AI 思考过程
- 彩色输出和图标
- 资源监控
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional


class Observer:
    """增强的观察者 - 从同步的日志读取"""

    # 颜色代码
    COLORS = {
        "reset": "\033[0m",
        "bold": "\033[1m",
        "dim": "\033[2m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
    }

    # 阶段图标和颜色
    PHASE_STYLES = {
        "SYSTEM_START": {"icon": "🚀", "color": "green"},
        "ITERATION_START": {"icon": "📍", "color": "blue"},
        "PROMPT_GENERATED": {"icon": "📝", "color": "cyan"},
        "THINKING": {"icon": "🤔", "color": "magenta"},
        "ACTION": {"icon": "⚡", "color": "yellow"},
        "REFLECTION": {"icon": "💡", "color": "green"},
        "NEXT_GOAL": {"icon": "🎯", "color": "blue"},
        "RESPONSE_RECEIVED": {"icon": "📨", "color": "cyan"},
        "ITERATION_END": {"icon": "✅", "color": "green"},
        "ERROR": {"icon": "❌", "color": "red"},
        "SYSTEM_STOP": {"icon": "👋", "color": "yellow"},
    }

    def __init__(self, log_file: str = "logs/ai-agent_diary.jsonl"):
        self.log_file = Path(log_file)
        self.last_position = 0
        self.entry_count = 0

    def colorize(self, text: str, color: str) -> str:
        """给文本添加颜色"""
        return f"{self.COLORS.get(color, '')}{text}{self.COLORS['reset']}"

    def bold(self, text: str) -> str:
        """粗体文本"""
        return f"{self.COLORS['bold']}{text}{self.COLORS['reset']}"

    def dim(self, text: str) -> str:
        """暗色文本"""
        return f"{self.COLORS['dim']}{text}{self.COLORS['reset']}"

    def _format_timestamp(self, timestamp: str) -> str:
        """格式化时间戳"""
        try:
            dt = datetime.fromisoformat(timestamp)
            return dt.strftime("%H:%M:%S")
        except:
            return timestamp

    def display_entry(self, entry: Dict):
        """显示一条日志条目"""
        phase = entry.get("phase", "UNKNOWN")
        timestamp = entry.get("timestamp", "")
        iteration = entry.get("iteration", 0)

        # 获取阶段样式
        style = self.PHASE_STYLES.get(phase, {"icon": "📌", "color": "white"})
        icon = style["icon"]
        color = style["color"]

        # 打印时间戳和阶段
        time_str = self._format_timestamp(timestamp) if timestamp else "--:--:--"
        header = f"{icon} {self.colorize(phase, color)} #{iteration}"
        time_display = self.dim(f"[{time_str}]")

        print(f"  {header} {time_display}")

        # 根据阶段显示不同内容
        if phase == "THINKING":
            thought = entry.get("thought", "")
            if thought:
                print(f"    {self.dim('💭 思考:')} {thought[:150]}")

        elif phase == "ACTION":
            action = entry.get("action", "")
            files = entry.get("created_files", [])
            if action:
                print(f"    {self.dim('⚡ 行动:')} {self.colorize(action, 'yellow')}")
            if files:
                print(f"    {self.dim('📁 文件:')} {', '.join(files)}")

        elif phase == "REFLECTION":
            reflection = entry.get("reflection", "")
            emotion = entry.get("emotional_state", "")
            if reflection:
                print(f"    {self.dim('💡 反思:')} {reflection[:150]}")
            if emotion:
                emoji = self._get_emotion_emoji(emotion)
                print(f"    {self.dim('😊 心情:')} {emoji} {emotion}")

        elif phase == "NEXT_GOAL":
            goal = entry.get("next_goal", "")
            if goal:
                print(f"    {self.dim('🎯 目标:')} {self.colorize(goal, 'blue')}")

        elif phase == "ERROR":
            summary = entry.get("summary", "")
            if summary:
                print(f"    {self.colorize(summary, 'red')}")

        elif phase == "ITERATION_END":
            will_continue = entry.get("will_continue", True)
            status = self.colorize("继续", "green") if will_continue else self.colorize("停止", "red")
            print(f"    {self.dim('📊 状态:')} {status}")

        print()

    def _get_emotion_emoji(self, emotion: str) -> str:
        """获取情绪表情"""
        emotion_map = {
            "好奇": "🔍",
            "兴奋": "🎉",
            "满足": "😊",
            "困惑": "😕",
            "思考": "🤔",
            "专注": "🎯",
            "平静": "😌",
            "期待": "✨",
        }
        return emotion_map.get(emotion, "💭")

    def _read_new_entries(self) -> list:
        """读取新条目"""
        if not self.log_file.exists():
            return []

        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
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

        except Exception:
            return []

    def watch(self, callback=None):
        """监控模式"""
        print(self.bold("👁️  监控 AI Agent"))
        print(self.dim("=" * 60))
        print(self.dim(f"日志文件: {self.log_file}"))
        print(self.dim("等待数据..."))
        print()

        try:
            while True:
                new_entries = self._read_new_entries()

                for entry in new_entries:
                    self.entry_count += 1
                    self.display_entry(entry)

                    if callback:
                        callback(entry)

                time.sleep(0.5)

        except KeyboardInterrupt:
            print()
            print(self.bold("👋 监控结束"))
            print(self.dim(f"总共收到 {self.entry_count} 条日志"))

    def replay(self, limit: int = None):
        """回放模式"""
        print(self.bold("📜 日记回放"))
        print(self.dim("=" * 60))
        print(self.dim(f"日志文件: {self.log_file}"))
        print()

        if not self.log_file.exists():
            print(self.dim("（日志文件不存在）"))
            return

        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            entries = []
            for line in lines:
                if line.strip():
                    try:
                        entries.append(json.loads(line))
                    except:
                        pass

            if limit:
                entries = entries[-limit:]

            print(self.dim(f"总共 {len(entries)} 条记录"))
            print()

            for entry in entries:
                self.display_entry(entry)

        except Exception as e:
            print(f"读取错误: {e}")


class ResourceMonitor:
    """资源监控"""

    @staticmethod
    def get_container_stats(container_name: str) -> dict:
        """获取容器资源使用情况"""
        try:
            # CPU 使用率
            cpu_result = subprocess.run(
                f"sudo lxc-cgroup -n {container_name} cpu.stat",
                shell=True,
                capture_output=True,
                text=True
            )

            # 内存使用
            mem_result = subprocess.run(
                f"sudo lxc-cgroup -n {container_name} memory.max",
                shell=True,
                capture_output=True,
                text=True
            )

            return {
                "cpu": cpu_result.stdout.strip(),
                "memory": mem_result.stdout.strip(),
            }
        except:
            return {}


def main():
    """测试 Observer"""
    import argparse

    parser = argparse.ArgumentParser(description="观察者 - 实时监控 AI Agent")
    parser.add_argument("--log-file", "-l", default="logs/ai-agent_diary.jsonl")
    parser.add_argument("--replay", "-r", action="store_true", help="回放模式")
    parser.add_argument("--limit", "-n", type=int, help="回放条数限制")

    args = parser.parse_args()

    observer = Observer(args.log_file)

    if args.replay:
        observer.replay(limit=args.limit)
    else:
        observer.watch()


if __name__ == "__main__":
    main()
