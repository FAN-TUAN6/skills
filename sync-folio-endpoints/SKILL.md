---
name: sync-folio-endpoints
description: 自动同步 Controller 接口到 FOLIO ModuleDescriptor 文件（支持自动发现项目结构、多类型接口分类）
command: /sync-folio-endpoints
---

# FOLIO 接口同步工具

自动扫描项目中的 Controller 文件，提取接口定义并同步到 `ModuleDescriptor-template.json`，用于 FOLIO/Okapi 注册。

## 使用方式

### 基本用法

```bash
# 同步所有 Controller（自动发现）
/sync-folio-endpoints

# 同步指定 Controller
/sync-folio-endpoints InstanceController

# 显示帮助
/sync-folio-endpoints --help
```

### Python 脚本用法

```bash
# 自动发现并同步
python3 ~/.claude/skills/sync-folio-endpoints/sync_folio_endpoints.py

# 同步指定 Controller
python3 ~/.claude/skills/sync-folio-endpoints/sync_folio_endpoints.py InstanceController

# 指定路径
python3 ~/.claude/skills/sync-folio-endpoints/sync_folio_endpoints.py \
  --controller-dir /path/to/controller \
  --descriptor /path/to/ModuleDescriptor-template.json
```

## 支持的注解

- `@RequestMapping("/path")` - 类级别基础路径
- `@PostMapping` / `@PostMapping("/path")` - POST 请求
- `@GetMapping` / `@GetMapping("/path")` - GET 请求
- `@PutMapping` / `@PutMapping("/path")` - PUT 请求
- `@DeleteMapping` / `@DeleteMapping("/path")` - DELETE 请求
- `@ApiOperation(value = "描述")` - 用于识别定时任务（如果包含"定时"）

## 接口分类规则

### 业务接口（默认）
- 路径：**不包含** `/_/tenant`
- 方法：**不**匹配定时任务规则
- 存放位置：`provides` 中无 `interfaceType` 的 provider

### _tenant 系统接口
- 判断依据：路径包含 `/_/tenant`
- 存放位置：`provides` 中 `id: "_tenant"`, `interfaceType: "system"`

### _timer 定时任务接口
- 判断依据（满足任一）：
  - `@ApiOperation` 包含"定时"
  - 路径包含"job"（不区分大小写）
  - 方法名包含"job"（不区分大小写）
- 存放位置：`provides` 中 `id: "_timer"`, `interfaceType: "system"`
- ⚠️ **注意**：新检测到的定时任务需要手动编辑文件填入 `unit` 和 `delay`

## 环境变量

```bash
export FOLIO_CONTROLLER_DIRS=/path/to/controller1,/path/to/controller2
export FOLIO_DESCRIPTOR_PATH=/path/to/ModuleDescriptor-template.json
```
