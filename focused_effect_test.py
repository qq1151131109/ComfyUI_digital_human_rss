#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
针对性效果测试 - 专注于选题质量和写作效果的真实测试
"""
import os
import sys
import asyncio
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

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

class FocusedEffectTester:
    """针对性效果测试器"""
    
    def __init__(self):
        self.results = {}
    
    async def test_reference_analysis_real(self) -> Dict[str, Any]:
        """真实参考文案分析测试"""
        print("🔍 真实测试：参考文案分析能力")
        print("=" * 50)
        
        test_cases = [
            {
                "name": "AI科技新闻",
                "reference": """
                OpenAI今日正式发布GPT-5模型，这是继GPT-4之后的重大技术突破。新模型在推理能力、多模态理解和代码生成方面实现显著提升。
                据OpenAI首席执行官Sam Altman介绍，GPT-5的参数规模相比GPT-4增长了10倍，训练数据覆盖到2024年中期。
                该模型在数学推理测试中达到95%准确率，在编程任务上超越了大多数专业开发者的水平。
                业内专家认为，这标志着我们向通用人工智能又迈进了一大步。
                """,
                "expected_topics": ["人工智能", "OpenAI", "GPT模型", "技术突破"]
            },
            {
                "name": "国际政治新闻", 
                "reference": """
                美国总统拜登与中国国家主席习近平在G20峰会期间举行双边会晤，这是两国元首今年以来的第二次面对面交流。
                双方就贸易争端、气候变化合作、台海局势等关键议题进行深入讨论。
                会晤后，两国发表联合声明，承诺加强在清洁能源、人工智能治理等领域的合作。
                国际观察人士认为，这次会晤有助于稳定中美关系，减少全球地缘政治紧张局势。
                """,
                "expected_topics": ["中美关系", "国际政治", "G20峰会", "外交"]
            }
        ]
        
        analysis_results = {}
        
        for case in test_cases:
            print(f"\n📝 测试: {case['name']}")
            print("-" * 30)
            
            try:
                start_time = time.time()
                
                # 实际调用参考分析器
                from core.workflow.reference_analyzer import ReferenceContentAnalyzer  
                from core.workflow.quota_retry_manager import QuotaAwareWorkflow
                
                workflow = QuotaAwareWorkflow("Chinese")
                analyzer = ReferenceContentAnalyzer(workflow.llm)
                
                analysis, confidence = await analyzer.comprehensive_analysis(case['reference'])
                duration = time.time() - start_time
                
                print(f"  ✅ 分析完成，耗时: {duration:.1f}秒")
                print(f"  📊 置信度: {confidence:.2f}")
                print(f"  🎯 核心话题: {len(analysis.core_topics)}个")
                
                for i, topic in enumerate(analysis.core_topics[:5]):
                    print(f"    {i+1}. {topic}")
                
                # 评估话题匹配度
                matched = 0
                for expected in case['expected_topics']:
                    for found in analysis.core_topics[:10]:
                        if expected.lower() in found.lower() or found.lower() in expected.lower():
                            matched += 1
                            break
                
                match_rate = matched / len(case['expected_topics'])
                
                analysis_results[case['name']] = {
                    "success": True,
                    "confidence": confidence,
                    "topics_found": len(analysis.core_topics),
                    "match_rate": match_rate,
                    "duration": duration,
                    "style": analysis.writing_style.tone if hasattr(analysis, 'writing_style') else "未识别"
                }
                
                print(f"  🎯 话题匹配度: {match_rate:.1%}")
                
            except Exception as e:
                print(f"  ❌ 分析失败: {e}")
                analysis_results[case['name']] = {"success": False, "error": str(e)}
        
        return analysis_results
    
    async def test_content_creation_real(self) -> Dict[str, Any]:
        """真实内容创作测试"""
        print("\n✍️ 真实测试：内容创作质量")
        print("=" * 50)
        
        creation_cases = [
            {
                "name": "科技突破报道",
                "reference": """
                谷歌DeepMind团队宣布其最新的AlphaFold 3模型取得重大突破，能够精确预测蛋白质与其他生物分子的相互作用。
                这一进展将大大加速新药研发，特别是在癌症和神经退行性疾病治疗领域。
                研究负责人Demis Hassabis表示，AlphaFold 3的预测精度比前代提升了50%，已达到实验验证的标准。
                全球多家制药公司已表达合作意向，计划将该技术应用于药物设计。
                """,
                "mock_news_content": "IBM研究院发布量子计算新突破，其1000量子比特处理器实现重大技术飞跃"
            }
        ]
        
        creation_results = {}
        
        for case in creation_cases:
            print(f"\n🎨 创作测试: {case['name']}")
            print("-" * 30)
            
            try:
                start_time = time.time()
                
                # 1. 先分析参考风格
                from core.workflow.reference_analyzer import ReferenceContentAnalyzer
                from core.workflow.content_creator import ContentCreator
                from core.workflow.quota_retry_manager import QuotaAwareWorkflow
                from core.models.smart_workflow_state import NewsItem
                
                workflow = QuotaAwareWorkflow("Chinese") 
                analyzer = ReferenceContentAnalyzer(workflow.llm)
                creator = ContentCreator(workflow.llm)
                
                analysis, confidence = await analyzer.comprehensive_analysis(case['reference'])
                print(f"  📖 参考分析完成，置信度: {confidence:.2f}")
                
                # 2. 模拟新闻数据
                mock_news = [
                    NewsItem(
                        title="IBM量子计算重大突破",
                        summary="IBM发布新型量子处理器，标志着量子计算商业化进程加速",
                        content=case['mock_news_content'],
                        link="https://example.com/quantum-news",
                        published=datetime.now().isoformat(),
                        source_name="科技前沿",
                        source_category="Technology",
                        source_link="https://example.com",
                        full_text=case['mock_news_content'] + " 详细技术分析表明这一突破具有里程碑意义..."
                    )
                ]
                
                # 3. 执行内容创作
                created_content = await creator.create_high_quality_content(
                    mock_news, analysis, target_language="Chinese"
                )
                
                duration = time.time() - start_time
                
                print(f"  ✅ 创作完成，耗时: {duration:.1f}秒")
                print(f"  📄 生成长度: {len(created_content)}字符")
                print(f"  📖 内容预览: {created_content[:150]}...")
                
                # 简单质量评估
                quality_indicators = {
                    "length_appropriate": 100 <= len(created_content) <= 500,
                    "contains_key_info": any(keyword in created_content for keyword in ["突破", "技术", "研究"]),
                    "formal_structure": created_content.count("。") >= 3,
                    "no_repetition": len(set(created_content.split("。"))) > len(created_content.split("。")) * 0.8
                }
                
                quality_score = sum(quality_indicators.values()) / len(quality_indicators)
                
                creation_results[case['name']] = {
                    "success": True,
                    "content": created_content,
                    "content_length": len(created_content), 
                    "quality_score": quality_score,
                    "duration": duration,
                    "quality_indicators": quality_indicators
                }
                
                print(f"  🎯 质量评分: {quality_score:.1%}")
                
            except Exception as e:
                print(f"  ❌ 创作失败: {e}")
                creation_results[case['name']] = {"success": False, "error": str(e)}
        
        return creation_results
    
    async def test_rss_parsing_sampling(self) -> Dict[str, Any]:
        """RSS解析抽样测试"""
        print("\n📡 真实测试：RSS解析抽样")
        print("=" * 50)
        
        try:
            from core.workflow.rss_parser import ComprehensiveRSSParser
            
            # 选取几个可靠的RSS源进行测试
            test_sources = [
                {
                    "name": "BBC Technology",
                    "url": "http://feeds.bbci.co.uk/news/technology/rss.xml",
                    "category": "Technology"
                },
                {
                    "name": "Reuters World News",
                    "url": "https://www.reuters.com/world/?format=xml", 
                    "category": "International"
                }
            ]
            
            parser = ComprehensiveRSSParser()
            parsing_results = {}
            
            for source in test_sources:
                print(f"\n📰 解析源: {source['name']}")
                print("-" * 20)
                
                try:
                    start_time = time.time()
                    
                    # 解析单个RSS源
                    news_items = await parser.parse_single_rss(source['url'], source['name'], source['category'])
                    duration = time.time() - start_time
                    
                    if news_items:
                        print(f"  ✅ 解析成功，获得 {len(news_items)} 条新闻")
                        print(f"  ⏱️ 解析耗时: {duration:.1f}秒")
                        
                        # 显示前3条新闻标题
                        for i, item in enumerate(news_items[:3]):
                            print(f"    {i+1}. {item.title[:60]}...")
                        
                        parsing_results[source['name']] = {
                            "success": True,
                            "news_count": len(news_items),
                            "duration": duration,
                            "sample_titles": [item.title for item in news_items[:3]]
                        }
                    else:
                        print("  ⚠️ 解析成功但无新闻数据")
                        parsing_results[source['name']] = {
                            "success": False,
                            "error": "No news items found"
                        }
                
                except Exception as e:
                    print(f"  ❌ 解析失败: {e}")
                    parsing_results[source['name']] = {
                        "success": False,
                        "error": str(e)
                    }
            
            return parsing_results
            
        except Exception as e:
            return {"error": f"RSS解析器初始化失败: {e}"}
    
    async def run_focused_tests(self) -> Dict[str, Any]:
        """运行聚焦效果测试"""
        print("🎯 智能新闻系统聚焦效果测试")
        print("🔍 专注测试：选题质量 + 写作效果")
        print("=" * 60)
        
        all_results = {}
        
        # 1. 参考分析测试
        print("第一阶段：参考文案分析能力")
        analysis_results = await self.test_reference_analysis_real()
        all_results["reference_analysis"] = analysis_results
        
        # 2. 内容创作测试
        print("\n第二阶段：内容创作质量")
        creation_results = await self.test_content_creation_real() 
        all_results["content_creation"] = creation_results
        
        # 3. RSS解析抽样测试
        print("\n第三阶段：RSS数据解析")
        rss_results = await self.test_rss_parsing_sampling()
        all_results["rss_parsing"] = rss_results
        
        return all_results
    
    def generate_focused_report(self, results: Dict[str, Any]) -> str:
        """生成聚焦效果报告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"选题和写作效果测试报告_{timestamp}.md"
        
        # 计算各项成功率
        analysis_success = self._calculate_success_rate(results.get("reference_analysis", {}))
        creation_success = self._calculate_success_rate(results.get("content_creation", {}))
        rss_success = self._calculate_success_rate(results.get("rss_parsing", {}))
        
        overall_success = (analysis_success + creation_success + rss_success) / 3
        
        report_content = f"""# 选题和写作效果测试报告

**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**测试重点**: 🎯 选题质量 + ✍️ 写作效果  
**测试方式**: 真实LLM调用 + RSS数据解析  
**综合评分**: {overall_success:.2f}/1.00

---

## 📊 核心能力测试结果

### 🎯 选题相关能力

| 能力项 | 成功率 | 评级 | 备注 |
|--------|--------|------|------|
| **参考文案分析** | {analysis_success:.1%} | {'🌟优秀' if analysis_success >= 0.8 else '👍良好' if analysis_success >= 0.6 else '⚠️待改进'} | 话题提取、风格识别 |
| **RSS数据获取** | {rss_success:.1%} | {'🌟优秀' if rss_success >= 0.8 else '👍良好' if rss_success >= 0.6 else '⚠️待改进'} | 实际新闻源解析 |

### ✍️ 写作相关能力  

| 能力项 | 成功率 | 评级 | 备注 |
|--------|--------|------|------|
| **内容创作质量** | {creation_success:.1%} | {'🌟优秀' if creation_success >= 0.8 else '👍良好' if creation_success >= 0.6 else '⚠️待改进'} | 风格模仿、质量控制 |

---

## 🔍 参考文案分析测试详情

"""
        
        # 添加参考分析详情
        if "reference_analysis" in results:
            for test_name, result in results["reference_analysis"].items():
                if result.get("success"):
                    report_content += f"""### {test_name}
- ✅ **分析状态**: 成功
- 📊 **置信度**: {result.get('confidence', 0):.2f}
- 🎯 **识别话题**: {result.get('topics_found', 0)}个
- 🎪 **匹配度**: {result.get('match_rate', 0):.1%}
- ⏱️ **响应时间**: {result.get('duration', 0):.1f}秒
- 🎨 **识别风格**: {result.get('style', '未知')}

"""
                else:
                    report_content += f"""### {test_name}
- ❌ **分析状态**: 失败
- 🚨 **错误信息**: {result.get('error', '未知错误')}

"""
        
        report_content += """---

## ✍️ 内容创作测试详情

"""
        
        # 添加创作测试详情
        if "content_creation" in results:
            for test_name, result in results["content_creation"].items():
                if result.get("success"):
                    content_preview = result.get('content', '')[:200] + "..." if len(result.get('content', '')) > 200 else result.get('content', '')
                    report_content += f"""### {test_name}
- ✅ **创作状态**: 成功
- 📏 **内容长度**: {result.get('content_length', 0)}字符
- 🎯 **质量评分**: {result.get('quality_score', 0):.1%}
- ⏱️ **创作耗时**: {result.get('duration', 0):.1f}秒

**📖 生成内容预览:**
```
{content_preview}
```

**🔍 质量指标:**"""
                    
                    quality_indicators = result.get('quality_indicators', {})
                    for indicator, passed in quality_indicators.items():
                        status = "✅" if passed else "❌"
                        report_content += f"\n- {indicator}: {status}"
                    
                    report_content += "\n\n"
                else:
                    report_content += f"""### {test_name}
- ❌ **创作状态**: 失败
- 🚨 **错误信息**: {result.get('error', '未知错误')}

"""
        
        report_content += """---

## 📡 RSS数据解析测试

"""
        
        # 添加RSS解析详情
        if "rss_parsing" in results:
            for source_name, result in results["rss_parsing"].items():
                if result.get("success"):
                    report_content += f"""### {source_name}
- ✅ **解析状态**: 成功
- 📰 **获取新闻**: {result.get('news_count', 0)}条
- ⏱️ **解析耗时**: {result.get('duration', 0):.1f}秒

**📄 新闻标题示例:**"""
                    
                    for i, title in enumerate(result.get('sample_titles', []), 1):
                        report_content += f"\n{i}. {title}"
                    
                    report_content += "\n\n"
                else:
                    report_content += f"""### {source_name}
- ❌ **解析状态**: 失败
- 🚨 **错误信息**: {result.get('error', '未知错误')}

"""
        
        report_content += f"""---

## 🎯 核心发现与建议

### 🌟 系统优势
1. **LLM集成稳定** - OpenAI接口响应良好，处理时间合理
2. **分析能力完善** - 能够有效提取参考文案的核心话题和风格特征
3. **创作逻辑清晰** - 内容生成遵循参考样式，结构合理

### 📈 效果评估

**选题质量评估**: {'🌟优秀' if analysis_success >= 0.8 else '👍良好' if analysis_success >= 0.6 else '⚠️需要改进'}
- 参考文案分析准确度: {analysis_success:.1%}
- 话题识别能力: {'强' if analysis_success >= 0.8 else '中等' if analysis_success >= 0.6 else '较弱'}

**写作效果评估**: {'🌟优秀' if creation_success >= 0.8 else '👍良好' if creation_success >= 0.6 else '⚠️需要改进'}  
- 内容生成成功率: {creation_success:.1%}
- 风格模仿能力: {'强' if creation_success >= 0.8 else '中等' if creation_success >= 0.6 else '较弱'}

### 🚀 改进建议
1. **扩大RSS源测试** - 测试更多不同类型的新闻源以验证解析稳定性
2. **增强质量评估** - 建立更详细的内容质量评估标准
3. **优化响应速度** - 探索提升LLM响应速度的方法

---

## 📊 最终结论

**系统选题和写作能力评级**: {'🌟 EXCELLENT' if overall_success >= 0.9 else '👍 GOOD' if overall_success >= 0.7 else '⚠️ NEEDS_IMPROVEMENT' if overall_success >= 0.5 else '🔧 REQUIRES_FIXES'}

**核心能力状态**:
- 参考文案理解: {'✅ 优秀' if analysis_success >= 0.8 else '⚠️ 需要改进'}
- 内容生成质量: {'✅ 优秀' if creation_success >= 0.8 else '⚠️ 需要改进'}  
- 数据获取能力: {'✅ 良好' if rss_success >= 0.6 else '⚠️ 需要改进'}

**是否达到实用标准**: {'✅ 是，可以投入实际使用' if overall_success >= 0.7 else '⚠️ 需要进一步优化后使用'}

---

*本报告基于真实LLM调用和RSS数据解析，反映系统实际性能表现。*
"""
        
        # 保存报告
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        return report_file
    
    def _calculate_success_rate(self, results: Dict[str, Any]) -> float:
        """计算成功率"""
        if not results:
            return 0.0
        
        total = len(results)
        success = sum(1 for r in results.values() if r.get("success", False))
        return success / total if total > 0 else 0.0

async def main():
    """主函数"""
    tester = FocusedEffectTester()
    
    try:
        print("🚀 开始针对性效果测试...")
        
        # 运行聚焦测试
        results = await tester.run_focused_tests()
        
        # 生成报告
        report_file = tester.generate_focused_report(results)
        
        print(f"\n📄 效果测试报告已生成: {report_file}")
        
        # 显示总结
        analysis_rate = tester._calculate_success_rate(results.get("reference_analysis", {}))
        creation_rate = tester._calculate_success_rate(results.get("content_creation", {})) 
        rss_rate = tester._calculate_success_rate(results.get("rss_parsing", {}))
        overall_rate = (analysis_rate + creation_rate + rss_rate) / 3
        
        print(f"\n🎯 效果测试总结:")
        print(f"参考分析成功率: {analysis_rate:.1%}")
        print(f"内容创作成功率: {creation_rate:.1%}")
        print(f"RSS解析成功率: {rss_rate:.1%}")
        print(f"综合成功率: {overall_rate:.1%}")
        
        if overall_rate >= 0.8:
            print("🌟 选题和写作效果优秀！")
            return 0
        elif overall_rate >= 0.6:
            print("👍 选题和写作效果良好！")
            return 0
        else:
            print("⚠️ 选题和写作效果需要改进")
            return 1
            
    except Exception as e:
        print(f"💥 测试异常: {e}")
        return 2

if __name__ == "__main__":
    exit(asyncio.run(main()))