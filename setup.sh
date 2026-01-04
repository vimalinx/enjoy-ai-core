#!/bin/bash
# AI Agent - LXC 环境一键安装脚本

set -e

echo "================================"
echo "AI Agent - LXC 环境安装"
echo "================================"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查是否为 root
if [ "$EUID" -eq 0 ]; then
   echo -e "${RED}请勿使用 root 用户运行此脚本${NC}"
   echo "请使用普通用户，脚本会在需要时使用 sudo"
   exit 1
fi

# 检查 LXC
echo "🔍 检查 LXC..."
if ! command -v lxc-start &> /dev/null; then
    echo -e "${YELLOW}LXC 未安装，正在安装...${NC}"
    sudo apt update
    sudo apt install -y lxc lxc-templates

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ LXC 安装成功${NC}"
    else
        echo -e "${RED}❌ LXC 安装失败${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✅ LXC 已安装${NC}"
fi

# 检查 Python
echo ""
echo "🔍 检查 Python..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 未安装${NC}"
    echo "请先安装 Python 3"
    exit 1
else
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo -e "${GREEN}✅ Python 已安装: $PYTHON_VERSION${NC}"
fi

# 创建目录结构
echo ""
echo "📁 创建目录结构..."
mkdir -p lxc_agent/{workspace,ai_home/{my_space,logs}}
mkdir -p host_manager
mkdir -p config
mkdir -p logs
mkdir -p scripts
echo -e "${GREEN}✅ 目录结构创建完成${NC}"

# 复制文件到容器目录
echo ""
echo "📦 准备容器文件..."
if [ -f "reflective_agent.py" ]; then
    cp reflective_agent.py lxc_agent/
    echo -e "${GREEN}  ✅ reflective_agent.py${NC}"
else
    echo -e "${YELLOW}  ⚠️  reflective_agent.py 不存在，跳过${NC}"
fi

if [ -f "observer.py" ]; then
    cp observer.py lxc_agent/
    echo -e "${GREEN}  ✅ observer.py${NC}"
else
    echo -e "${YELLOW}  ⚠️  observer.py 不存在，跳过${NC}"
fi

if [ -f "run_reflective.sh" ]; then
    cp run_reflective.sh lxc_agent/
    echo -e "${GREEN}  ✅ run_reflective.sh${NC}"
else
    echo -e "${YELLOW}  ⚠️  run_reflective.sh 不存在，跳过${NC}"
fi

# 创建配置文件
echo ""
echo "⚙️  生成配置文件..."
cat > config/agent_config.json <<EOF
{
  "container_name": "ai-agent",
  "max_iterations": null,
  "workspace": "/home/ai/workspace",
  "log_file": "/home/ai/ai_home/logs/diary.jsonl",
  "state_file": "/home/ai/ai_home/state.json",
  "diary_file": "/home/ai/ai_home/my_space/diary.jsonl"
}
EOF
echo -e "${GREEN}  ✅ config/agent_config.json${NC}"

# 创建容器配置
cat > config/container.conf <<EOF
# AI Agent 容器配置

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

# 终端设置
lxc.tty.max = 4
EOF
echo -e "${GREEN}  ✅ config/container.conf${NC}"

# 创建 README
cat > config/USAGE.txt <<EOF
AI Agent 使用指南
=================

1. 初始化容器
   python3 host_manager/cli.py init

2. 启动容器
   python3 host_manager/cli.py start

3. 监控日志
   python3 host_manager/cli.py watch

4. 查看状态
   python3 host_manager/cli.py status

5. 执行命令
   python3 host_manager/cli.py exec --cmd "ls -la /home/ai"

6. 创建快照
   python3 host_manager/cli.py snapshot --name before_test

7. 恢复快照
   python3 host_manager/cli.py restore --name before_test

8. 停止容器
   python3 host_manager/cli.py stop

9. 销毁容器
   python3 host_manager/cli.py destroy
EOF
echo -e "${GREEN}  ✅ config/USAGE.txt${NC}"

# 设置权限
chmod +x host_manager/*.py
chmod +x lxc_agent/*.sh 2>/dev/null || true

# 完成
echo ""
echo "================================"
echo -e "${GREEN}✅ 安装完成！${NC}"
echo "================================"
echo ""
echo "📋 下一步操作:"
echo ""
echo "1. 创建容器:"
echo "   python3 host_manager/cli.py init"
echo ""
echo "2. 查看帮助:"
echo "   python3 host_manager/cli.py --help"
echo ""
echo "3. 查看使用指南:"
echo "   cat config/USAGE.txt"
echo ""
echo -e "${YELLOW}💡 提示: 首次创建容器需要下载系统镜像，可能需要几分钟${NC}"
echo ""
