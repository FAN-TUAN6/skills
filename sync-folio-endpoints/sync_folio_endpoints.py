#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sync Controller endpoints to ModuleDescriptor-template.json
自动同步 Controller 接口到 FOLIO ModuleDescriptor
支持自动发现项目结构、多类型接口分类（业务/tenant/timer）
"""

import re
import json
import sys
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# 默认配置（可通过命令行参数或环境变量覆盖）
DEFAULT_CONTROLLER_DIR = None  # 自动发现
DEFAULT_DESCRIPTOR_PATH = None  # 自动发现


def find_project_root(start_path: Optional[Path] = None) -> Optional[Path]:
    """
    自动查找项目根目录（通过查找 pom.xml 或 descriptors 目录）
    """
    if start_path is None:
        start_path = Path.cwd()

    current = start_path.resolve()
    while current != current.parent:
        # 检查是否是 Maven 项目（有 pom.xml）
        if (current / "pom.xml").exists():
            return current
        # 检查是否有 descriptors 目录
        if (current / "descriptors").is_dir():
            return current
        current = current.parent

    return None


def find_controller_dirs(project_root: Path) -> List[Path]:
    """
    在项目中递归查找所有 Controller 目录
    查找模式: **/controller/*Controller.java
    """
    controller_dirs = set()

    # 在项目中查找所有 Controller.java 文件
    for controller_file in project_root.rglob("*Controller.java"):
        # 检查文件是否在 controller 目录中
        if "controller" in controller_file.parent.parts:
            controller_dirs.add(controller_file.parent)

    return sorted(controller_dirs)


def find_descriptor_path(project_root: Path) -> Optional[Path]:
    """
    查找 ModuleDescriptor-template.json 文件
    通常在 descriptors/ModuleDescriptor-template.json
    """
    # 常见路径
    possible_paths = [
        project_root / "descriptors" / "ModuleDescriptor-template.json",
        project_root / "descriptors" / "ModuleDescriptor.json",
        project_root / "ModuleDescriptor-template.json",
    ]

    for path in possible_paths:
        if path.exists():
            return path

    # 如果没有找到，尝试在 descriptors 目录中搜索
    descriptors_dir = project_root / "descriptors"
    if descriptors_dir.exists():
        for json_file in descriptors_dir.glob("*.json"):
            if "ModuleDescriptor" in json_file.name:
                return json_file

    return None


def get_config() -> Tuple[List[Path], Path]:
    """
    获取配置：Controller 目录列表和 Descriptor 路径
    优先级：环境变量 > 自动发现 > 默认值
    """
    # 检查环境变量
    controller_dirs_env = os.environ.get("FOLIO_CONTROLLER_DIRS")
    descriptor_path_env = os.environ.get("FOLIO_DESCRIPTOR_PATH")

    if controller_dirs_env and descriptor_path_env:
        controller_dirs = [Path(p.strip()) for p in controller_dirs_env.split(",")]
        descriptor_path = Path(descriptor_path_env)
        return controller_dirs, descriptor_path

    # 自动发现项目根目录
    project_root = find_project_root()

    if project_root is None:
        print("❌ 无法自动发现项目根目录")
        print("   请确保当前目录在项目内，或设置环境变量：")
        print("   export FOLIO_CONTROLLER_DIRS=/path/to/controller")
        print("   export FOLIO_DESCRIPTOR_PATH=/path/to/ModuleDescriptor-template.json")
        sys.exit(1)

    print(f"📁 自动发现项目根目录: {project_root}")

    # 查找 Controller 目录
    if controller_dirs_env:
        controller_dirs = [Path(p.strip()) for p in controller_dirs_env.split(",")]
    else:
        controller_dirs = find_controller_dirs(project_root)
        if not controller_dirs:
            print("❌ 未找到 Controller 目录")
            print("   请确保项目中有 **/controller/*Controller.java 文件")
            sys.exit(1)

    # 查找 Descriptor 文件
    if descriptor_path_env:
        descriptor_path = Path(descriptor_path_env)
    else:
        descriptor_path = find_descriptor_path(project_root)
        if descriptor_path is None:
            print("❌ 未找到 ModuleDescriptor 文件")
            print("   请确保项目中有 descriptors/ModuleDescriptor-template.json")
            sys.exit(1)

    return controller_dirs, descriptor_path


def parse_controller_file(file_path: Path) -> Optional[Dict]:
    """
    解析 Controller 文件，提取接口信息
    现在还会提取方法名和 @ApiOperation 内容
    """
    content = file_path.read_text(encoding='utf-8')

    # 检查是否是 RestController
    if '@RestController' not in content:
        return None

    # 提取类名
    class_match = re.search(r'public\s+class\s+(\w+)', content)
    if not class_match:
        return None
    class_name = class_match.group(1)

    # 提取 @RequestMapping 基础路径
    base_path = ""
    mapping_match = re.search(r'@RequestMapping\(["\']?([^"\')]+)["\']?\)', content)
    if mapping_match:
        base_path = mapping_match.group(1).strip('/"\'')

    # 提取 HTTP 方法映射（包含方法名和 @ApiOperation）
    endpoints = []

    # 查找所有方法定义，提取方法名和注解
    # 匹配模式：注解 + 可选的 public + 返回类型 + 方法名 + 参数
    method_pattern = re.compile(
        r'(?:@ApiOperation\s*\(\s*[^)]*value\s*=\s*["\']([^"\']*)["\'][^)]*\))?\s*'  # @ApiOperation (可选)
        r'(?:@[A-Za-z]+\s*(?:\([^)]*\))?\s*)*'  # 其他注解
        r'(@(?:Get|Post|Put|Delete)Mapping)\s*(?:\(\s*["\']?([^"\')\s]*)["\']?\s*\))?\s*'  # HTTP 方法注解
        r'(?:public\s+)?(?:\w+(?:<[^>]+>)?\s+)?(\w+)\s*\(',  # 返回类型和方法名
        re.MULTILINE | re.DOTALL
    )

    # 更简单的方法：先找 HTTP Mapping 注解，然后向前查找 @ApiOperation
    http_patterns = [
        (r'@GetMapping\s*(?:\(\s*["\']?([^"\')\s]*)["\']?\s*\))?', 'GET', 'get'),
        (r'@PostMapping\s*(?:\(\s*["\']?([^"\')\s]*)["\']?\s*\))?', 'POST', 'post'),
        (r'@PutMapping\s*(?:\(\s*["\']?([^"\')\s]*)["\']?\s*\))?', 'PUT', 'put'),
        (r'@DeleteMapping\s*(?:\(\s*["\']?([^"\')\s]*)["\']?\s*\))?', 'DELETE', 'delete'),
    ]

    for pattern, http_method, http_method_lower in http_patterns:
        for match in re.finditer(pattern, content):
            method_path = match.group(1).strip('/"\'') if match.group(1) else ""

            # 获取匹配位置，查找方法名和 @ApiOperation
            pos = match.start()
            before_content = content[max(0, pos - 500):pos]

            # 提取方法名
            method_name_match = re.search(r'(?:public\s+)?(?:\w+(?:<[^>]+>)?\s+)?(\w+)\s*\(', content[pos:pos + 200])
            method_name = method_name_match.group(1) if method_name_match else ""

            # 提取 @ApiOperation value
            api_operation = ""
            api_match = re.search(r'@ApiOperation\s*\(\s*[^)]*value\s*=\s*["\']([^"\']*)["\']', before_content)
            if api_match:
                api_operation = api_match.group(1)

            endpoints.append({
                "methods": [http_method],
                "controller": class_name,
                "method_path": method_path,
                "http_method": http_method_lower,
                "method_name": method_name,
                "api_operation": api_operation
            })

    return {
        "class_name": class_name,
        "base_path": base_path,
        "endpoints": endpoints
    }


def is_timer_job(endpoint: Dict) -> bool:
    """
    判断是否是定时任务接口
    判断依据：
    1. @ApiOperation 包含"定时"
    2. 路径包含"job"
    3. 方法名包含"job"（不区分大小写）
    """
    api_operation = endpoint.get("api_operation", "")
    method_path = endpoint.get("method_path", "")
    method_name = endpoint.get("method_name", "")

    # 检查 @ApiOperation 是否包含"定时"
    if "定时" in api_operation:
        return True

    # 检查路径和方法名是否包含 "job"（不区分大小写）
    if "job" in method_path.lower():
        return True
    if "job" in method_name.lower():
        return True

    return False


def is_tenant_endpoint(endpoint: Dict) -> bool:
    """
    判断是否是租户接口
    判断依据：路径包含 /_/tenant
    """
    base_path = endpoint.get("base_path", "")
    method_path = endpoint.get("method_path", "")

    # 组合完整路径
    full_path = f"/{base_path}/{method_path}".replace("//", "/")

    return "/_/tenant" in full_path


def generate_handler(endpoint: Dict, context_path: str = "catalogue") -> Dict:
    """
    生成 ModuleDescriptor 中的 handler 条目
    """
    base_path = endpoint.get("base_path", "")
    method_path = endpoint["method_path"]
    http_method = endpoint["http_method"]

    # 组合完整路径
    if base_path:
        if method_path:
            full_path = f"/{context_path}/{base_path}/{method_path}"
            permission = f"{context_path}.{base_path}.{method_path}.{http_method}"
        else:
            # 方法路径为空，只使用基础路径
            full_path = f"/{context_path}/{base_path}"
            permission = f"{context_path}.{base_path}.{http_method}"
    else:
        if method_path:
            full_path = f"/{context_path}/{method_path}"
            permission = f"{context_path}.{method_path}.{http_method}"
        else:
            # 都为空（不应该发生）
            full_path = f"/{context_path}"
            permission = f"{context_path}.{http_method}"

    handler = {
        "methods": endpoint["methods"],
        "pathPattern": full_path,
        "permissionsRequired": [permission]
    }

    return handler


def generate_timer_handler(endpoint: Dict, context_path: str = "catalogue") -> Dict:
    """
    生成定时任务 handler 条目
    包含空字符串的 unit 和 delay 字段
    """
    handler = generate_handler(endpoint, context_path)
    # 添加定时任务特有字段（空字符串，需用户手动配置）
    handler["modulePermissions"] = []
    handler["unit"] = ""
    handler["delay"] = ""

    return handler


def generate_tenant_handler(endpoint: Dict, context_path: str = "catalogue") -> Dict:
    """
    生成租户接口 handler 条目
    """
    base_path = endpoint.get("base_path", "")
    method_path = endpoint["method_path"]

    # 组合完整路径
    if base_path:
        if method_path:
            full_path = f"/{context_path}/{base_path}/{method_path}"
        else:
            full_path = f"/{context_path}/{base_path}"
    else:
        if method_path:
            full_path = f"/{context_path}/{method_path}"
        else:
            full_path = f"/{context_path}"

    return {
        "methods": endpoint["methods"],
        "pathPattern": full_path,
        "modulePermissions": []
    }


def load_module_descriptor(descriptor_path: Path) -> Dict:
    """
    加载 ModuleDescriptor 文件
    """
    with open(descriptor_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_module_descriptor(descriptor: Dict, descriptor_path: Path):
    """
    保存 ModuleDescriptor 文件
    """
    with open(descriptor_path, 'w', encoding='utf-8') as f:
        json.dump(descriptor, f, indent=2, ensure_ascii=False)
        f.write('\n')


def get_or_create_provider(descriptor: Dict, provider_id: str, interface_type: Optional[str] = None) -> Dict:
    """
    获取或创建 provider
    """
    for provider in descriptor.get("provides", []):
        if provider.get("id") == provider_id:
            # 检查 interfaceType 是否匹配
            if (interface_type is None and "interfaceType" not in provider) or \
               (interface_type is not None and provider.get("interfaceType") == interface_type):
                return provider

    # 创建新的 provider
    new_provider = {
        "id": provider_id,
        "version": "1.0",
        "handlers": []
    }
    if interface_type:
        new_provider["interfaceType"] = interface_type

    descriptor["provides"].append(new_provider)
    return new_provider


def get_context_path(descriptor: Dict) -> str:
    """
    从 ModuleDescriptor 中提取 context path
    通常是业务 provider 的 id
    """
    for provider in descriptor.get("provides", []):
        # 找到没有 interfaceType 的 provider
        if "interfaceType" not in provider:
            return provider.get("id", "catalogue")

    return "catalogue"


def get_existing_path_patterns(descriptor: Dict) -> set:
    """
    获取已存在的 pathPattern 集合（跨所有 providers）
    """
    patterns = set()
    for provider in descriptor.get("provides", []):
        for handler in provider.get("handlers", []):
            patterns.add(handler.get("pathPattern"))
    return patterns


def sync_controllers(controller_dirs: List[Path], descriptor_path: Path, target_controller: Optional[str] = None):
    """
    同步 Controller 到 ModuleDescriptor
    """
    print(f"🔄 正在同步 Controller 到 ModuleDescriptor...")
    print(f"📁 Controller 目录: {', '.join(str(d) for d in controller_dirs)}")
    print(f"📄 ModuleDescriptor: {descriptor_path}")
    print()

    # 加载 ModuleDescriptor
    descriptor = load_module_descriptor(descriptor_path)
    existing_patterns = get_existing_path_patterns(descriptor)

    # 获取 context path
    context_path = get_context_path(descriptor)
    print(f"📝 Context Path: /{context_path}")

    # 准备收集新 handlers
    business_handlers = []
    tenant_handlers = []
    timer_handlers = []
    timer_warnings = []  # 用于收集定时任务警告

    # 扫描 Controller 文件
    if target_controller:
        # 处理完整路径或 Controller 名称
        if "/" in target_controller or "\\" in target_controller:
            controller_file = Path(target_controller)
            if not controller_file.exists():
                print(f"❌ Controller 文件不存在: {target_controller}")
                return
            controller_files = [controller_file]
        else:
            if not target_controller.endswith("Controller"):
                target_controller += "Controller"
            # 在所有目录中查找
            controller_files = []
            for ctrl_dir in controller_dirs:
                candidate = ctrl_dir / f"{target_controller}.java"
                if candidate.exists():
                    controller_files.append(candidate)
                    break
            if not controller_files:
                print(f"❌ Controller 不存在: {target_controller}")
                return
    else:
        # 扫描所有 Controller 目录
        controller_files = []
        for ctrl_dir in controller_dirs:
            controller_files.extend(ctrl_dir.glob("*Controller.java"))

    processed_files = 0
    total_endpoints = 0

    for controller_file in sorted(controller_files):
        result = parse_controller_file(controller_file)
        if not result:
            continue

        processed_files += 1
        endpoint_count = len(result['endpoints'])
        total_endpoints += endpoint_count

        print(f"📋 处理: {result['class_name']}")
        print(f"   基础路径: /{result['base_path']}")
        print(f"   接口数量: {endpoint_count}")

        for endpoint in result['endpoints']:
            endpoint['base_path'] = result['base_path']

            # 分类处理
            if is_tenant_endpoint(endpoint):
                handler = generate_tenant_handler(endpoint, context_path)
                if handler['pathPattern'] not in existing_patterns:
                    print(f"   ✅ [TENANT] 新增: {handler['pathPattern']}")
                    tenant_handlers.append(handler)
                    existing_patterns.add(handler['pathPattern'])
                else:
                    print(f"   ⏭️  [TENANT] 跳过 (已存在): {handler['pathPattern']}")
            elif is_timer_job(endpoint):
                handler = generate_timer_handler(endpoint, context_path)
                if handler['pathPattern'] not in existing_patterns:
                    print(f"   ⚠️  [TIMER] 新增: {handler['pathPattern']} (需手动配置 unit 和 delay)")
                    timer_handlers.append(handler)
                    timer_warnings.append({
                        "path": handler['pathPattern'],
                        "method_name": endpoint.get('method_name', ''),
                        "api_operation": endpoint.get('api_operation', '')
                    })
                    existing_patterns.add(handler['pathPattern'])
                else:
                    print(f"   ⏭️  [TIMER] 跳过 (已存在): {handler['pathPattern']}")
            else:
                handler = generate_handler(endpoint, context_path)
                if handler['pathPattern'] not in existing_patterns:
                    print(f"   ✅ 新增: {handler['pathPattern']}")
                    business_handlers.append(handler)
                    existing_patterns.add(handler['pathPattern'])
                else:
                    print(f"   ⏭️  跳过 (已存在): {handler['pathPattern']}")

        print()

    # 添加到 ModuleDescriptor
    total_new = 0

    if business_handlers:
        business_provider = get_or_create_provider(descriptor, context_path)
        business_provider["handlers"].extend(business_handlers)
        business_provider["handlers"].sort(key=lambda x: x["pathPattern"])
        total_new += len(business_handlers)

    if tenant_handlers:
        tenant_provider = get_or_create_provider(descriptor, "_tenant", "system")
        tenant_provider["handlers"].extend(tenant_handlers)
        tenant_provider["handlers"].sort(key=lambda x: x["pathPattern"])
        total_new += len(tenant_handlers)

    if timer_handlers:
        timer_provider = get_or_create_provider(descriptor, "_timer", "system")
        timer_provider["handlers"].extend(timer_handlers)
        timer_provider["handlers"].sort(key=lambda x: x["pathPattern"])
        total_new += len(timer_handlers)

    # 保存文件
    if total_new > 0:
        save_module_descriptor(descriptor, descriptor_path)
        print(f"🎉 成功! 新增 {total_new} 个接口描述")
        print(f"💾 已保存到: {descriptor_path}")
    else:
        print("ℹ️ 没有新的接口需要添加")

    # 输出定时任务警告
    if timer_warnings:
        print("\n" + "=" * 60)
        print("⚠️  警告：发现新的定时任务接口!")
        print("=" * 60)
        print("以下接口已添加到 _timer provider，但需要手动配置 unit 和 delay:")
        print()
        for warning in timer_warnings:
            print(f"   📍 {warning['path']}")
            if warning['method_name']:
                print(f"      方法名: {warning['method_name']}")
            if warning['api_operation']:
                print(f"      描述: {warning['api_operation']}")
            print(f"      请手动编辑 {descriptor_path} 添加 unit（如 minute/hour）和 delay 值")
            print()
        print("=" * 60)

    # 统计
    print(f"\n📊 统计:")
    print(f"   处理 Controller 文件: {processed_files}")
    print(f"   解析接口总数: {total_endpoints}")
    print(f"   新增业务接口: {len(business_handlers)}")
    print(f"   新增租户接口: {len(tenant_handlers)}")
    print(f"   新增定时任务: {len(timer_handlers)}")
    print(f"   总计新增: {total_new}")


def main():
    # 解析命令行参数
    target_controller = None
    custom_controller_dir = None
    custom_descriptor_path = None

    # 显示帮助信息
    if len(sys.argv) > 1 and sys.argv[1] in ("--help", "-h"):
        print("""FOLIO Controller 接口同步工具

用法:
  python3 sync_folio_endpoints.py [选项] [Controller名称或路径]

选项:
  --help, -h              显示此帮助信息
  --controller-dir DIR    指定 Controller 目录
  --descriptor PATH       指定 ModuleDescriptor 文件路径

参数:
  Controller名称或路径     如果只提供名称（如 InstanceController），
                          则在所有发现的目录中查找

示例:
  # 同步所有 Controller（自动发现）
  python3 sync_folio_endpoints.py

  # 同步指定 Controller
  python3 sync_folio_endpoints.py InstanceController

  # 指定路径
  python3 sync_folio_endpoints.py --controller-dir /path/to/controller --descriptor /path/to/descriptor.json

环境变量:
  FOLIO_CONTROLLER_DIRS    Controller 目录（逗号分隔）
  FOLIO_DESCRIPTOR_PATH    ModuleDescriptor 文件路径
""")
        sys.exit(0)

    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg in ("--controller-dir", "-c") and i + 1 < len(sys.argv):
            custom_controller_dir = sys.argv[i + 1]
            i += 2
        elif arg in ("--descriptor", "-d") and i + 1 < len(sys.argv):
            custom_descriptor_path = sys.argv[i + 1]
            i += 2
        elif not arg.startswith("-") and not target_controller:
            target_controller = arg
            i += 1
        else:
            i += 1

    # 如果指定了自定义路径
    if custom_controller_dir and custom_descriptor_path:
        controller_dirs = [Path(custom_controller_dir)]
        descriptor_path = Path(custom_descriptor_path)
    else:
        # 自动发现
        controller_dirs, descriptor_path = get_config()

    sync_controllers(controller_dirs, descriptor_path, target_controller)


if __name__ == "__main__":
    main()
