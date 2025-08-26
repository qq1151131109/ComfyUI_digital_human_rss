#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
核心功能测试脚本 - 测试智能新闻系统的核心组件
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

async def test_rss_parser():
    """测试RSS解析功能"""
    print("📡 测试RSS解析功能...")
    
    try:
        from core.workflow.rss_parser import ComprehensiveRSSParser
        
        # 创建RSS解析器
        parser = ComprehensiveRSSParser()
        
        # 测试解析单个RSS源
        test_sources = [
            {
                "name": "BBC News - Technology",
                "link": "http://feeds.bbci.co.uk/news/technology/rss.xml"
            },
            {
                "name": "TechCrunch",
                "link": "https://techcrunch.com/feed/"
            }
        ]
        
        print(f"  🔍 测试解析 {len(test_sources)} 个RSS源...")
        
        # 解析RSS源
        results = await parser.parse_rss_sources_concurrent(test_sources, max_sources=2)
        
        if results and len(results) > 0:
            total_news = sum(len(source_news) for source_news in results.values())
            print(f"  ✅ RSS解析成功: 解析了 {len(results)} 个源，获得 {total_news} 条新闻")
            
            # 显示示例新闻
            for source_name, news_list in list(results.items())[:1]:
                if news_list:
                    example_news = news_list[0]
                    print(f"  📄 示例新闻: {example_news.title[:50]}...")
            
            return True
        else:
            print("  ❌ RSS解析失败: 没有获得任何新闻")
            return False
            
    except Exception as e:
        print(f"  ❌ RSS解析异常: {e}")
        return False

async def test_reference_analyzer():
    """测试参考文案分析功能"""
    print("\n📝 测试参考文案分析功能...")
    
    try:
        from core.workflow.reference_analyzer import ReferenceContentAnalyzer
        
        # 创建分析器
        analyzer = ReferenceContentAnalyzer()
        
        # 测试文案
        test_reference = """
        今日科技新闻聚焦人工智能发展最新动态。据业内专家分析，
        AI技术在医疗、教育、金融等核心领域的应用正在加速推进，
        预计未来三年内将实现重大突破。各大科技公司纷纷加大研发投入，
        力图在这一关键技术领域抢占先机。
        """
        
        print("  🔍 分析参考文案...")
        
        # 执行分析
        analysis_result, confidence = await analyzer.comprehensive_analysis(test_reference.strip())
        
        if analysis_result and confidence > 0.5:
            print(f"  ✅ 分析成功: 置信度 {confidence:.2f}")
            print(f"  📊 核心话题数量: {len(analysis_result.core_topics)}")
            print(f"  🎯 检测到的风格: {analysis_result.style_characteristics.formality_level}")
            print(f"  📈 内容类型: {analysis_result.content_categorization.primary_category}")
            return True
        else:
            print(f"  ❌ 分析质量不达标: 置信度 {confidence:.2f}")
            return False
            
    except Exception as e:
        print(f"  ❌ 参考分析异常: {e}")
        return False

async def test_topic_clustering():
    """测试话题聚类功能"""
    print("\n🔗 测试话题聚类功能...")
    
    try:
        from core.workflow.topic_clustering import TopicClusteringEngine
        from core.models.smart_workflow_state import NewsItem
        
        # 创建聚类引擎
        clustering_engine = TopicClusteringEngine()
        
        # 创建测试新闻数据
        test_news = [
            NewsItem(
                title="OpenAI推出新版GPT模型，性能大幅提升",
                content="OpenAI今日发布了最新版本的GPT模型，在多项基准测试中表现优异...",
                source="TechCrunch",
                published_time=datetime.now(),
                url="https://example.com/news1"
            ),
            NewsItem(
                title="Google发布AI助手更新，增强对话能力",
                content="Google宣布其AI助手获得重大更新，对话理解和生成能力显著增强...",
                source="CNET",
                published_time=datetime.now(),
                url="https://example.com/news2"
            ),
            NewsItem(
                title="特斯拉发布自动驾驶技术新突破",
                content="特斯拉在其技术发布会上展示了最新的自动驾驶技术突破...",
                source="Electrek",
                published_time=datetime.now(),
                url="https://example.com/news3"
            ),
            NewsItem(
                title="苹果推出新款iPhone，搭载先进芯片",
                content="苹果公司今天发布了新款iPhone，搭载了自研的最新芯片技术...",
                source="The Verge",
                published_time=datetime.now(),
                url="https://example.com/news4"
            )
        ]
        
        print(f"  🔍 对 {len(test_news)} 条新闻进行聚类...")
        
        # 执行聚类
        clustering_results = await clustering_engine.perform_comprehensive_clustering(test_news)
        
        if clustering_results and len(clustering_results) > 0:
            print(f"  ✅ 聚类成功: 生成了 {len(clustering_results)} 个话题集群")
            
            for cluster_id, cluster in list(clustering_results.items())[:2]:  # 只显示前两个
                print(f"  📊 集群 '{cluster.cluster_name}': {len(cluster.news_items)}条新闻")
            
            return True
        else:
            print("  ❌ 聚类失败: 没有生成任何集群")
            return False
            
    except Exception as e:
        print(f"  ❌ 话题聚类异常: {e}")
        return False

async def test_content_creator():
    """测试内容创作功能"""
    print("\n✍️ 测试内容创作功能...")
    
    try:
        from core.workflow.content_creator import ContentCreator
        from core.workflow.reference_analyzer import ReferenceContentAnalyzer
        from core.models.smart_workflow_state import NewsItem
        from core.models.content_models import ReferenceAnalysis, StyleCharacteristics, ContentCategorization, AudienceAnalysis
        
        # 创建内容创作器
        creator = ContentCreator()
        
        # 模拟参考分析结果
        reference_analysis = ReferenceAnalysis(
            core_topics=["人工智能", "科技发展", "行业动态"],
            style_characteristics=StyleCharacteristics(
                formality_level="formal",
                tone="professional",
                structure_pattern="introduction-body-conclusion"
            ),
            content_categorization=ContentCategorization(
                primary_category="Technology",
                secondary_categories=["Artificial Intelligence", "Business"]
            ),
            audience_analysis=AudienceAnalysis(
                target_audience="tech_professionals",
                knowledge_level="intermediate"
            ),
            key_phrases=["最新发展", "技术突破", "行业影响"],
            structural_elements=["标题", "正文", "总结"]
        )
        
        # 模拟选中的新闻
        selected_news = [
            NewsItem(
                title="微软发布AI新产品，助力企业数字化转型",
                content="微软今日宣布推出全新AI产品套件，旨在帮助企业加速数字化转型进程...",
                source="Microsoft News",
                published_time=datetime.now(),
                url="https://example.com/news"
            )
        ]
        
        reference_text = "今日科技行业迎来重要发展，人工智能技术在各个领域的应用日趋成熟。"
        
        print("  🔍 创作新闻内容...")
        
        # 执行内容创作
        created_content, quality_assessment = await creator.create_high_quality_content(
            reference_text, reference_analysis, selected_news
        )
        
        if created_content and quality_assessment.overall_score > 0.6:
            print(f"  ✅ 内容创作成功: 质量评分 {quality_assessment.overall_score:.2f}")
            print(f"  📝 生成标题: {created_content.title[:50]}...")
            print(f"  📄 内容长度: {len(created_content.content)} 字符")
            return True
        else:
            score = quality_assessment.overall_score if quality_assessment else 0
            print(f"  ❌ 内容质量不达标: 评分 {score:.2f}")
            return False
            
    except Exception as e:
        print(f"  ❌ 内容创作异常: {e}")
        return False

async def main():
    """主测试函数"""
    print("🎯 智能新闻系统核心功能测试")
    print("=" * 50)
    
    # 测试用例
    test_cases = [
        ("RSS解析功能", test_rss_parser),
        ("参考文案分析", test_reference_analyzer),
        ("话题聚类功能", test_topic_clustering),
        ("内容创作功能", test_content_creator),
    ]
    
    results = []
    
    for test_name, test_func in test_cases:
        print(f"\n🔬 开始测试: {test_name}")
        try:
            result = await test_func()
            results.append((test_name, result, None))
        except Exception as e:
            print(f"  💥 测试异常: {e}")
            results.append((test_name, False, str(e)))
    
    # 输出测试总结
    print("\n" + "=" * 50)
    print("📊 核心功能测试总结:")
    print("-" * 30)
    
    passed_tests = 0
    total_tests = len(results)
    
    for test_name, success, error in results:
        status = "✅ 通过" if success else "❌ 失败"
        if error and not success:
            status += f" ({error[:30]}...)"
        print(f"{test_name:15} | {status}")
        if success:
            passed_tests += 1
    
    success_rate = passed_tests / total_tests
    print("-" * 30)
    print(f"总体结果: {passed_tests}/{total_tests} 通过 (成功率: {success_rate:.1%})")
    
    if success_rate >= 0.75:
        print("\n🎉 核心功能测试表现良好！")
        print("✨ 系统核心组件工作正常")
        return 0
    elif success_rate >= 0.5:
        print("\n⚠️ 核心功能测试部分通过，存在一些问题")
        return 1
    else:
        print("\n❌ 核心功能测试存在较多问题，需要修复")
        return 2

if __name__ == "__main__":
    exit(asyncio.run(main()))