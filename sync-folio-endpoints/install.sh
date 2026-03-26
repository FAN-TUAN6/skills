#!/bin/bash
# FOLIO 接口同步工具安装脚本
# Install script for sync-folio-endpoints

set -e

SKILL_NAME="sync-folio-endpoints"
SKILL_DIR="$HOME/.claude/skills/$SKILL_NAME"
REPO_URL="https://github.com/yourusername/sync-folio-endpoints"

echo "🔧 安装 FOLIO 接口同步工具..."
echo ""

# 检查是否已安装
if [ -d "$SKILL_DIR" ]; then
    echo "⚠️  $SKILL_NAME 已安装"
    read -p "是否覆盖安装? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$SKILL_DIR"
    else
        echo "安装已取消"
        exit 0
    fi
fi

# 创建目录
mkdir -p "$SKILL_DIR"

# 克隆仓库（如果从 GitHub 安装）
if command -v git &> /dev/null; then
    echo "📥 从 GitHub 克隆..."
    git clone "$REPO_URL.git" "$SKILL_DIR" --depth 1
else
    echo "❌ 需要 Git 才能安装"
    exit 1
fi

# 检查 Python
echo "🔍 检查 Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ 需要 Python 3.7+"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | grep -oE '[0-9]+\.[0-9]+')
echo "✅ Python 版本: $PYTHON_VERSION"

# 设置可执行权限
chmod +x "$SKILL_DIR/sync.sh"
chmod +x "$SKILL_DIR/sync_folio_endpoints.py"

echo ""
echo "✅ 安装完成!"
echo ""
echo "使用方法:"
echo "  /$SKILL_NAME                    # 同步所有 Controller"
echo "  /$SKILL_NAME InstanceController # 同步指定 Controller"
echo ""
echo "或直接使用 Python 脚本:"
echo "  python3 $SKILL_DIR/sync_folio_endpoints.py"
echo ""
