#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础功能测试脚本 - 测试不依赖LLM的基础组件
"""
import os
import sys
import asyncio
import json
from pathlib import Path
from datetime import datetime

# 设置项目根目录
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 加载环境变量
env_file = project_root / ".env"
if env_file.exists():
    with open(env_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value

def test_model_imports():
    """测试模型导入"""
    print("📦 测试数据模型导入...")
    
    try:
        from core.models.smart_workflow_state import (
            SmartWorkflowState, NewsItem, TopicCluster, ReferenceAnalysis
        )
        from core.models.content_models import (
            ContentType, TopicCategory, ProcessingPhase
        )
        
        print("  ✅ 基础模型导入成功")
        
        # 测试NewsItem创建
        test_news = NewsItem(
            title="测试新闻标题",
            content="这是一条测试新闻的内容...",
            source="Test Source",
            published_time=datetime.now(),
            url="https://example.com/test"
        )
        
        print(f"  ✅ NewsItem创建成功: {test_news.title}")
        return True
        
    except Exception as e:
        print(f"  ❌ 模型导入失败: {e}")
        return False

def test_config_loading():
    """测试配置加载"""
    print("\n⚙️ 测试配置加载...")
    
    try:
        # 测试RSS配置
        rss_config_file = project_root / "config" / "rss.json"
        with open(rss_config_file, 'r', encoding='utf-8') as f:
            rss_config = json.load(f)
        
        sources = rss_config["news_sources"]
        total_sources = sum(len(source_list) for source_list in sources.values())
        print(f"  ✅ RSS配置加载成功: {len(sources)}类别, {total_sources}源")
        
        # 测试参考脚本配置
        ref_config_file = project_root / "config" / "reference_scripts.json"
        with open(ref_config_file, 'r', encoding='utf-8') as f:
            ref_config = json.load(f)
        
        print(f"  ✅ 参考脚本配置加载成功: {len(ref_config)}风格")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 配置加载失败: {e}")
        return False

def test_rss_parser_basic():
    """测试RSS解析器基础功能（不实际联网）"""
    print("\n📡 测试RSS解析器基础功能...")
    
    try:
        from core.workflow.rss_parser import ComprehensiveRSSParser
        
        # 创建解析器
        parser = ComprehensiveRSSParser()
        print("  ✅ RSS解析器创建成功")
        
        # 检查解析器方法是否存在
        methods = [
            'parse_rss_sources_concurrent',
            'parse_single_rss_source',
            'clean_content',
            'is_content_fresh'
        ]
        
        for method in methods:
            if hasattr(parser, method):
                print(f"  ✅ 方法 {method} 存在")
            else:
                print(f"  ❌ 方法 {method} 不存在")
                return False
        
        return True
        
    except Exception as e:
        print(f"  ❌ RSS解析器测试失败: {e}")
        return False

def test_workflow_states():
    """测试工作流状态管理"""
    print("\n🔄 测试工作流状态管理...")
    
    try:
        from core.models.smart_workflow_state import SmartWorkflowState, NewsItem
        
        # 创建基础工作流状态
        workflow_state = SmartWorkflowState(
            reference_text="这是一个测试参考文本，用于验证工作流状态管理功能。",
            task_id="test_task_001"
        )
        
        print("  ✅ 工作流状态创建成功")
        print(f"  📝 任务ID: {workflow_state.task_id}")
        print(f"  📄 参考文本长度: {len(workflow_state.reference_text)}")
        
        # 测试添加新闻数据
        test_news = [
            NewsItem(
                title="测试新闻1",
                content="测试内容1...",
                source="Test Source 1",
                published_time=datetime.now(),
                url="https://example.com/1"
            ),
            NewsItem(
                title="测试新闻2", 
                content="测试内容2...",
                source="Test Source 2",
                published_time=datetime.now(),
                url="https://example.com/2"
            )
        ]
        
        workflow_state.all_news_raw = test_news
        print(f"  ✅ 添加了 {len(workflow_state.all_news_raw)} 条测试新闻")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 工作流状态测试失败: {e}")
        return False

def test_logger_functionality():
    """测试日志功能"""
    print("\n📋 测试日志功能...")
    
    try:
        from core.logger.logger_config import get_logger
        
        # 创建测试日志器
        logger = get_logger("test_logger")
        
        print("  ✅ 日志器创建成功")
        
        # 测试各种日志级别
        logger.debug("这是一条调试信息")
        logger.info("这是一条信息日志")
        logger.warning("这是一条警告")
        
        print("  ✅ 日志记录功能正常")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 日志功能测试失败: {e}")
        return False

def test_utilities():
    """测试工具函数"""
    print("\n🔧 测试工具函数...")
    
    try:
        from core.utils.utils import generate_task_id, format_datetime
        
        # 测试任务ID生成
        task_id = generate_task_id()
        print(f"  ✅ 任务ID生成: {task_id}")
        
        # 测试时间格式化
        now = datetime.now()
        formatted_time = format_datetime(now)
        print(f"  ✅ 时间格式化: {formatted_time}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 工具函数测试失败: {e}")
        return False

def test_environment_variables():
    """测试环境变量"""
    print("\n🌍 测试环境变量...")
    
    try:
        required_vars = [
            "NEWS_FRESHNESS_DAYS",
            "MAX_WORDS_LIMIT", 
            "LOG_LEVEL"
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.environ.get(var):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"  ❌ 缺少环境变量: {', '.join(missing_vars)}")
            return False
        
        # 测试LLM配置
        llm_configs = [
            "OPENAI_API_KEY",
            "DEEPSEEK_API_KEY", 
            "QWEN_API_KEY",
            "OPENROUTER_API_KEY"
        ]
        
        available_llm = []
        for config in llm_configs:
            if os.environ.get(config):
                available_llm.append(config)
        
        print(f"  ✅ 系统环境变量完整")
        print(f"  ✅ 可用LLM配置: {len(available_llm)}/{len(llm_configs)}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ 环境变量测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🧪 智能新闻系统基础功能测试")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        ("数据模型导入", test_model_imports),
        ("配置文件加载", test_config_loading),
        ("RSS解析器基础", test_rss_parser_basic),
        ("工作流状态管理", test_workflow_states),
        ("日志功能", test_logger_functionality),
        ("工具函数", test_utilities),
        ("环境变量", test_environment_variables),
    ]
    
    results = []
    
    for test_name, test_func in test_cases:
        try:
            result = test_func()
            results.append((test_name, result, None))
        except Exception as e:
            print(f"  💥 {test_name}测试异常: {e}")
            results.append((test_name, False, str(e)))
    
    # 输出测试总结
    print("\n" + "=" * 50)
    print("📊 基础功能测试总结:")
    print("-" * 35)
    
    passed_tests = 0
    total_tests = len(results)
    
    for test_name, success, error in results:
        status = "✅ 通过" if success else "❌ 失败"
        if error and not success:
            status += f" ({error[:25]}...)"
        print(f"{test_name:15} | {status}")
        if success:
            passed_tests += 1
    
    success_rate = passed_tests / total_tests
    print("-" * 35)
    print(f"总体结果: {passed_tests}/{total_tests} 通过 (成功率: {success_rate:.1%})")
    
    if success_rate >= 0.85:
        print("\n🎉 基础功能测试优秀！")
        print("✨ 系统基础组件工作正常，可以继续进行高级功能测试")
        return 0
    elif success_rate >= 0.7:
        print("\n⚠️ 基础功能测试良好，少数问题需要关注")
        return 1
    else:
        print("\n❌ 基础功能测试存在问题，建议先修复基础组件")
        return 2

if __name__ == "__main__":
    exit(main())