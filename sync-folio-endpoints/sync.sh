#!/bin/bash
# 同步 FOLIO Controller 接口到 ModuleDescriptor
# 用法: sync.sh [选项] [Controller名]
#
# 选项:
#   --help, -h              显示帮助信息
#   --controller-dir DIR    指定 Controller 目录
#   --descriptor PATH       指定 ModuleDescriptor 文件路径

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/sync_folio_endpoints.py" "$@"
