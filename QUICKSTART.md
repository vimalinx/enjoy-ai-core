# 快速开始指南

## 1. 安装

```bash
# 运行安装脚本
./setup.sh
```

## 2. 初始化容器

```bash
# 创建 LXC 容器（第一次需要几分钟下载镜像）
python3 host_manager/cli.py init
```

## 3. 使用

### 基础命令

```bash
# 启动容器
python3 host_manager/cli.py start

# 查看状态
python3 host_manager/cli.py status

# 监控日志
python3 host_manager/cli.py watch

# 停止容器
python3 host_manager/cli.py stop
```

### 高级命令

```bash
# 在容器内执行命令
python3 host_manager/cli.py exec --cmd "ls -la /home/ai"

# 创建快照
python3 host_manager/cli.py snapshot --name before_test

# 恢复快照
python3 host_manager/cli.py restore --name before_test

# 列出快照
python3 host_manager/cli.py list-snapshots

# 进入容器 shell
python3 host_manager/cli.py shell

# 销毁容器
python3 host_manager/cli.py destroy
```

## 测试

```bash
# 运行测试脚本
./test.sh
```

## 项目结构

```
enjoy-ai-core/
├── host_manager/          # 宿主机管理程序
│   ├── lxc_manager.py    # LXC 容器管理
│   ├── log_sync.py       # 日志同步
│   ├── observer.py       # 监控程序
│   └── cli.py            # 命令行接口
├── config/               # 配置文件
├── logs/                 # 日志文件
└── setup.sh             # 安装脚本
```

## 注意事项

1. **需要 sudo 权限** - LXC 操作需要 root 权限
2. **首次创建慢** - 第一次创建容器需要下载系统镜像
3. **资源限制** - 默认限制 2 核 CPU 和 2GB 内存
