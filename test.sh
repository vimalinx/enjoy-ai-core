#!/bin/bash
# 测试脚本 - 验证所有功能

set -e

echo "================================"
echo "AI Agent - 功能测试"
echo "================================"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 测试计数
TOTAL=0
PASSED=0
FAILED=0

# 测试函数
test_case() {
    local name="$1"
    local command="$2"

    TOTAL=$((TOTAL + 1))
    echo ""
    echo "测试 $TOTAL: $name"
    echo "命令: $command"
    echo "---"

    if eval "$command"; then
        echo -e "${GREEN}✅ 通过${NC}"
        PASSED=$((PASSED + 1))
    else
        echo -e "${RED}❌ 失败${NC}"
        FAILED=$((FAILED + 1))
    fi
}

# 1. 检查 LXC 是否安装
echo "🔍 检查环境..."
test_case "LXC 是否安装" "command -v lxc-start"

# 2. 检查 Python
test_case "Python 3 是否可用" "command -v python3"

# 3. 检查目录结构
test_case "目录结构是否存在" "[ -d host_manager ] && [ -d config ] && [ -d logs ]"

# 4. 检查 Python 模块
echo ""
echo "📦 检查 Python 模块..."

cd host_manager

test_case "LXC Manager 可导入" "python3 -c 'from lxc_manager import LXCManager; print(\"OK\")'"
test_case "Log Sync 可导入" "python3 -c 'from log_sync import LogSync; print(\"OK\")'"
test_case "Observer 可导入" "python3 -c 'from observer import Observer; print(\"OK\")'"
test_case "CLI 可导入" "python3 -c 'from cli import AIManagerCLI; print(\"OK\")'"

# 5. 测试 CLI 帮助
test_case "CLI 帮助命令" "python3 cli.py --help > /dev/null"

# 6. 测试 LXC Manager 检查功能
test_case "LXC Manager 检查" "python3 lxc_manager.py check > /dev/null"

cd ..

# 7. 检查配置文件
echo ""
echo "⚙️  检查配置文件..."
test_case "Agent 配置文件" "[ -f config/agent_config.json ]"
test_case "容器配置文件" "[ -f config/container.conf ]"

# 8. 验证 JSON 格式
test_case "Agent 配置 JSON 有效" "python3 -c \"import json; json.load(open('config/agent_config.json'))\""

# 总结
echo ""
echo "================================"
echo "测试总结"
echo "================================"
echo -e "总计: $TOTAL"
echo -e "${GREEN}通过: $PASSED${NC}"
echo -e "${RED}失败: $FAILED${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 所有测试通过！${NC}"
    echo ""
    echo "下一步:"
    echo "1. 运行安装脚本（如果还没有）:"
    echo "   ./setup.sh"
    echo ""
    echo "2. 初始化容器:"
    echo "   python3 host_manager/cli.py init"
    echo ""
    exit 0
else
    echo -e "${RED}❌ 部分测试失败${NC}"
    exit 1
fi
