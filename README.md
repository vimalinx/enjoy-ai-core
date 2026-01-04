# Reflective Autonomous Agent / 反思型自主代理

A self-reflective AI agent system that records its thoughts, actions, and learning process in real-time.

一个能够实时记录思考过程、行动和学习的自我反思 AI 代理系统。

## Features / 特性

- **Self-Reflection / 自我反思**: The agent records every thought process, action, and reflection in a detailed diary.
  代理会详细记录每一个思考过程、行动和反思。

- **Autonomous Learning / 自主学习**: Iterative thinking cycles with continuous improvement.
  通过迭代循环不断思考和改进。

- **Real-time Observation / 实时观察**: Observer program monitors the agent's thinking process in real-time.
  观察者程序实时监控代理的思考过程。

- **Persistent Memory / 持久化记忆**: All data is saved in `my_space/` directory.
  所有数据保存在 `my_space/` 目录中。

## Components / 组件

### 1. Reflective Agent / 反思型代理 (`reflective_agent.py`)

The core agent that:
- 核心代理功能：
  - Generates prompts with context
  - 生成带上下文的提示词
  - Calls Claude API for each iteration
  - 每次迭代调用 Claude API
  - Records thoughts, actions, and reflections
  - 记录思考、行动和反思
  - Maintains state in JSON format
  - 以 JSON 格式维护状态

### 2. Observer / 观察者 (`observer.py`)

A monitoring program that:
- 监控程序功能：
  - Reads diary entries in real-time
  - 实时读取日记条目
  - Displays colored output with emojis
  - 彩色输出带表情符号
  - Shows agent status and statistics
  - 显示代理状态和统计信息
  - Supports replay mode
  - 支持回放模式

### 3. Startup Script / 启动脚本 (`run_reflective.sh`)

Convenient script to manage the system:
- 便捷的系统管理脚本：
  - Start agent and observer together
  - 同时启动代理和观察者
  - Stop all processes
  - 停止所有进程
  - Watch mode (observer only)
  - 观察模式（仅观察者）
  - Replay mode (view history)
  - 回放模式（查看历史）

## Installation / 安装

```bash
# Clone the repository / 克隆仓库
git clone <repository-url>
cd enjoy-ai-core

# Ensure Python 3 is installed / 确保已安装 Python 3
python3 --version

# Make the startup script executable / 使启动脚本可执行
chmod +x run_reflective.sh
```

## Usage / 使用方法

### Start the System / 启动系统

```bash
# Start both agent and observer / 启动代理和观察者
./run_reflective.sh

# Start with max iterations / 限制最大迭代次数
MAX_ITERATIONS=10 ./run_reflective.sh
```

### Control Commands / 控制命令

```bash
# Stop the system / 停止系统
./run_reflective.sh stop

# Watch mode (observer only) / 观察模式（仅观察者）
./run_reflective.sh watch

# Replay diary / 回放日记
./run_reflective.sh replay

# Replay last 20 entries / 回放最近 20 条
./run_reflective.sh replay 20
```

### Direct Python Usage / 直接使用 Python

```bash
# Run the agent / 运行代理
python3 reflective_agent.py [--max-iterations N] [--work-dir PATH]

# Run the observer / 运行观察者
python3 observer.py [--watch] [--replay] [--limit N]
```

## Data Structure / 数据结构

All data is stored in `my_space/`:
所有数据存储在 `my_space/` 中：

```
my_space/
├── state.json      # Agent state / 代理状态
├── diary.jsonl     # Thought diary / 思考日记
├── prompt.txt      # Current prompt / 当前提示词
├── response.txt    # Latest response / 最新响应
└── agent.log       # Execution log / 执行日志
```

### State Format / 状态格式 (`state.json`)

```json
{
  "iteration": 0,
  "start_time": "2025-01-04T12:00:00",
  "total_thoughts": 0,
  "total_actions": 0,
  "goals": ["next goal"],
  "achievements": ["what was learned"],
  "last_thought": "latest thought",
  "last_action": "latest action"
}
```

### Diary Format / 日记格式 (`diary.jsonl`)

Each line is a JSON object:
每行是一个 JSON 对象：

```json
{
  "timestamp": "2025-01-04T12:00:00",
  "iteration": 0,
  "phase": "THINKING|ACTION|REFLECTION|NEXT_GOAL",
  "summary": "brief description",
  "thought": "detailed thought",
  "action": "action taken",
  "reflection": "what was learned",
  "next_goal": "next objective"
}
```

## How It Works / 工作原理

1. **Iteration Start / 迭代开始**: The agent generates a prompt with current state and recent diary
   代理根据当前状态和最近日记生成提示词

2. **Thinking / 思考**: Claude responds with thoughts, actions, and reflections
   Claude 响应思考、行动和反思

3. **Recording / 记录**: All responses are recorded in the diary
   所有响应记录到日记中

4. **State Update / 状态更新**: Agent updates its state with new information
   代理用新信息更新状态

5. **Repeat / 重复**: Process continues until stopped or max iterations reached
   持续重复直到停止或达到最大迭代次数

## Requirements / 要求

- Python 3.7+
- Claude CLI (installed and configured)
- Linux/macOS/WSL environment

## Project Status / 项目状态

This is an experimental autonomous agent system for research and learning purposes.
这是一个用于研究和学习的实验性自主代理系统。

## License / 许可证

MIT License

---

**Enjoy watching the AI think! / 享受观察 AI 思考的过程！**
