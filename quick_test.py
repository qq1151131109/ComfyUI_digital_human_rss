#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试脚本 - 验证系统基础功能
"""
import os
import sys
import json
from pathlib import Path

# 设置项目根目录
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_config_loading():
    """测试配置文件加载"""
    print("🔧 测试配置文件...")
    
    # 检查.env文件
    env_file = project_root / ".env"
    if env_file.exists():
        print(f"✓ 环境配置文件存在: {env_file}")
        
        # 加载环境变量
        with open(env_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        config_count = 0
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value
                config_count += 1
        
        print(f"✓ 已加载 {config_count} 个配置项")
        
        # 检查关键配置
        key_configs = [
            "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL",
            "DEEPSEEK_API_KEY", "QWEN_API_KEY", "OPENROUTER_API_KEY"
        ]
        
        available_configs = []
        for config in key_configs:
            if os.environ.get(config):
                available_configs.append(config)
        
        print(f"✓ 可用LLM配置: {len(available_configs)}个")
        for config in available_configs[:3]:  # 只显示前3个
            masked_value = f"{os.environ[config][:8]}..." if len(os.environ[config]) > 8 else "***"
            print(f"  - {config}: {masked_value}")
        
        return True
    else:
        print("❌ .env配置文件不存在")
        return False

def test_rss_config():
    """测试RSS配置"""
    print("\n📡 测试RSS配置...")
    
    rss_config_file = project_root / "config" / "rss.json"
    if rss_config_file.exists():
        try:
            with open(rss_config_file, 'r', encoding='utf-8') as f:
                rss_config = json.load(f)
            
            if isinstance(rss_config, dict) and "news_sources" in rss_config:
                sources = rss_config["news_sources"]
                categories = set()
                total_sources = 0
                
                for category, source_list in sources.items():
                    categories.add(category)
                    total_sources += len(source_list)
                
                print(f"✓ RSS配置加载成功")
                print(f"✓ 新闻分类: {len(categories)}个 ({', '.join(list(categories)[:5])}...)")
                print(f"✓ 新闻源总数: {total_sources}个")
                return True
            else:
                print("❌ RSS配置格式错误")
                return False
        except json.JSONDecodeError as e:
            print(f"❌ RSS配置解析失败: {e}")
            return False
    else:
        print("❌ RSS配置文件不存在")
        return False

def test_reference_scripts():
    """测试参考脚本配置"""
    print("\n📝 测试参考脚本配置...")
    
    ref_config_file = project_root / "config" / "reference_scripts.json"
    if ref_config_file.exists():
        try:
            with open(ref_config_file, 'r', encoding='utf-8') as f:
                ref_config = json.load(f)
            
            if isinstance(ref_config, dict):
                styles = list(ref_config.keys())
                print(f"✓ 参考脚本配置加载成功")
                print(f"✓ 风格类型: {len(styles)}个 ({', '.join(styles)})")
                
                # 检查每个风格的脚本数量
                for style in styles[:3]:  # 只检查前3个
                    scripts = ref_config[style]
                    print(f"  - {style}: {len(scripts)}个脚本")
                
                return True
            else:
                print("❌ 参考脚本配置格式错误")
                return False
        except json.JSONDecodeError as e:
            print(f"❌ 参考脚本配置解析失败: {e}")
            return False
    else:
        print("❌ 参考脚本配置文件不存在")
        return False

def test_import_core_modules():
    """测试核心模块导入"""
    print("\n🔍 测试核心模块导入...")
    
    modules_to_test = [
        ("基础模块", [
            "core.logger.logger_config",
            "core.models.content_models",
            "core.models.smart_workflow_state",
        ]),
        ("RSS解析", [
            "core.workflow.rss_parser",
        ]),
        ("工作流模块", [
            "core.workflow.reference_analyzer",
            "core.workflow.topic_clustering", 
            "core.workflow.content_creator",
        ])
    ]
    
    import_results = {}
    
    for module_group, modules in modules_to_test:
        print(f"\n  📦 {module_group}:")
        group_results = []
        
        for module_name in modules:
            try:
                __import__(module_name)
                print(f"    ✓ {module_name}")
                group_results.append((module_name, True, None))
            except Exception as e:
                print(f"    ❌ {module_name}: {str(e)[:50]}...")
                group_results.append((module_name, False, str(e)))
        
        import_results[module_group] = group_results
    
    # 统计导入结果
    total_modules = sum(len(results) for results in import_results.values())
    successful_imports = sum(
        sum(1 for _, success, _ in results if success) 
        for results in import_results.values()
    )
    
    print(f"\n  📊 模块导入结果: {successful_imports}/{total_modules} 成功")
    
    return successful_imports / total_modules >= 0.8

def test_llm_config():
    """测试LLM配置可用性"""
    print("\n🤖 测试LLM配置...")
    
    llm_configs = [
        ("OpenAI", "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"),
        ("DeepSeek", "DEEPSEEK_API_KEY", "DEEPSEEK_MODEL"),
        ("千问", "QWEN_API_KEY", "QWEN_BASE_URL", "QWEN_MODEL"),
        ("OpenRouter", "OPENROUTER_API_KEY", "OPENROUTER_BASE_URL"),
    ]
    
    available_configs = 0
    
    for config_name, *config_keys in llm_configs:
        has_config = all(os.environ.get(key) for key in config_keys[:2])  # 至少需要API_KEY和一个其他配置
        if has_config:
            print(f"  ✓ {config_name}: 配置完整")
            available_configs += 1
        else:
            missing = [key for key in config_keys if not os.environ.get(key)]
            print(f"  ❌ {config_name}: 缺少 {', '.join(missing[:2])}")
    
    print(f"\n  📊 可用LLM服务: {available_configs}/{len(llm_configs)}个")
    
    return available_configs > 0

def main():
    """主测试函数"""
    print("🎯 智能新闻系统快速测试")
    print("=" * 50)
    
    test_results = []
    
    # 运行各项测试
    tests = [
        ("配置文件加载", test_config_loading),
        ("RSS配置", test_rss_config),
        ("参考脚本配置", test_reference_scripts),
        ("核心模块导入", test_import_core_modules),
        ("LLM配置", test_llm_config),
    ]
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            test_results.append((test_name, result, None))
        except Exception as e:
            test_results.append((test_name, False, str(e)))
            print(f"❌ {test_name}测试异常: {e}")
    
    # 输出总结
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    print("-" * 30)
    
    passed_tests = 0
    total_tests = len(test_results)
    
    for test_name, success, error in test_results:
        status = "✅ 通过" if success else f"❌ 失败"
        if error and not success:
            status += f" ({error[:30]}...)"
        print(f"{test_name:15} | {status}")
        if success:
            passed_tests += 1
    
    success_rate = passed_tests / total_tests
    
    print("-" * 30)
    print(f"总体结果: {passed_tests}/{total_tests} 通过 (成功率: {success_rate:.1%})")
    
    if success_rate >= 0.8:
        print("\n🎉 系统基础测试通过！")
        print("✨ 可以尝试启动服务: python main.py")
        return 0
    elif success_rate >= 0.6:
        print("\n⚠️ 系统基础测试部分通过，建议修复失败项目后再启动服务")
        return 1
    else:
        print("\n❌ 系统基础测试失败较多，请检查配置和依赖")
        return 2

if __name__ == "__main__":
    exit(main())