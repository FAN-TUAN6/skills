# sync-folio-endpoints

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-green.svg)](https://claude.ai/code)

一个 [Claude Code](https://claude.ai/code) 技能，用于自动同步 Spring Boot Controller 接口到 FOLIO ModuleDescriptor 文件。

## 功能特性

- 🔍 **自动发现项目结构** - 自动查找 Controller 目录和 ModuleDescriptor 文件
- 🏷️ **智能接口分类** - 自动区分业务接口、租户接口和定时任务接口
- ⚠️ **定时任务警告** - 检测到新定时任务时提醒手动配置
- 🚀 **多项目支持** - 适用于任意 FOLIO 项目结构

## 安装

### 方式 1：通过 Claude Code 安装（推荐）

```bash
# 克隆到 skills 目录
mkdir -p ~/.claude/skills
git clone https://github.com/FAN-TUAN6/skills/blob/main/sync-folio-endpoints.git ~/.claude/skills/sync-folio-endpoints
```

### 方式 2：一键安装脚本

```bash
curl -fsSL https://raw.githubusercontent.com/FAN-TUAN6/skills/blob/main/sync-folio-endpoints/main/install.sh | bash
```

### 方式 3：手动安装

1. 下载最新发布版本
2. 解压到 `~/.claude/skills/sync-folio-endpoints/`

## 使用方法

在项目目录中执行：

```bash
# 同步所有 Controller
/sync-folio-endpoints

# 或同步指定 Controller
/sync-folio-endpoints InstanceController
```

### 支持的注解

- `@RequestMapping("/path")` - 类级别基础路径
- `@PostMapping` / `@PostMapping("/path")` - POST 请求
- `@GetMapping` / `@GetMapping("/path")` - GET 请求
- `@PutMapping` / `@PutMapping("/path")` - PUT 请求
- `@DeleteMapping` / `@DeleteMapping("/path")` - DELETE 请求
- `@ApiOperation(value = "描述")` - 用于识别定时任务

### 接口分类规则

| 类型 | 判断依据 | 存放位置 |
|------|---------|---------|
| 业务接口 | 默认 | `provides[].id = contextPath` |
| _tenant | 路径含 `/_/tenant` | `provides[].id = _tenant` |
| _timer | `@ApiOperation` 含"定时" 或 路径/方法含 "job" | `provides[].id = _timer` |

## 环境变量

```bash
# 自定义 Controller 目录（多个用逗号分隔）
export FOLIO_CONTROLLER_DIRS=/path/to/controller1,/path/to/controller2

# 自定义 ModuleDescriptor 路径
export FOLIO_DESCRIPTOR_PATH=/path/to/ModuleDescriptor-template.json
```

## 示例输出

```
🔄 正在同步 Controller 到 ModuleDescriptor...
📁 Controller 目录: /project/catalogue-controller/src/.../controller
📄 ModuleDescriptor: /project/descriptors/ModuleDescriptor-template.json
📝 Context Path: /catalogue

📋 处理: BatchPlanImportController
   基础路径: /batchPlanImport
   接口数量: 8
   ✅ 新增: /catalogue/batchPlanImport/downloadInsTemplate
   ⚠️  [TIMER] 新增: /catalogue/batchPlanImport/retrieveJob (需手动配置 unit 和 delay)
   ✅ 新增: /catalogue/batchPlanImport/importList

🎉 成功! 新增 8 个接口描述
💾 已保存到: ModuleDescriptor-template.json

============================================================
⚠️  警告：发现新的定时任务接口!
============================================================
以下接口已添加到 _timer provider，但需要手动配置 unit 和 delay:

   📍 /catalogue/batchPlanImport/retrieveJob
      方法名: retrieveJob
      描述: 定时检索任务
      请手动编辑 /project/descriptors/ModuleDescriptor-template.json
      添加 unit（如 minute/hour）和 delay 值

============================================================

📊 统计:
   处理 Controller 文件: 46
   解析接口总数: 312
   新增业务接口: 7
   新增租户接口: 0
   新增定时任务: 1
   总计新增: 8
```

## 项目结构

```
sync-folio-endpoints/
├── SKILL.md                    # Claude Code 技能元数据
├── README.md                   # 本文件
├── LICENSE                     # MIT 许可证
├── install.sh                  # 安装脚本
├── sync_folio_endpoints.py     # 主 Python 脚本
└── sync.sh                     # Bash 快捷脚本
```

## 贡献

欢迎提交 Issue 和 Pull Request！

## 作者

智慧图书馆事业部：高天伟

## 许可证

[MIT](LICENSE)
