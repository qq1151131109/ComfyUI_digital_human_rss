#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test Executor
测试执行器 - 自动化执行完整测试套件
"""
import os
import sys
import json
import time
import requests
import subprocess
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.logger.logger_config import get_logger

logger = get_logger("test_executor")


@dataclass
class TestResult:
    """测试结果"""
    test_id: str
    test_name: str
    category: str
    status: str  # PASS, FAIL, ERROR, SKIP
    duration: float
    details: Dict[str, Any]
    error_message: Optional[str] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class ComprehensiveTestExecutor:
    """综合测试执行器"""
    
    def __init__(self, host: str = "localhost", port: int = 9101):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.server_process = None
        self.test_results: List[TestResult] = []
        self.start_time = None
        
        # 测试数据
        self.test_data = {
            "formal_news_style": """
            据权威机构最新发布的经济数据显示，全球主要经济体第三季度GDP增长率普遍超出预期。
            其中，发达经济体平均增长2.1%，新兴市场经济体增长4.3%，显示出强劲的复苏态势。
            专家分析认为，科技创新、绿色转型和数字经济发展成为推动经济增长的新引擎。
            国际货币基金组织预测，在政策支持和市场信心恢复的双重作用下，
            全球经济有望在未来两年内实现稳定增长，为各国带来新的发展机遇。
            """,
            
            "conversational_style": """
            大家好！今天来聊聊最近很火的人工智能话题。你们有没有发现，
            AI技术现在真的是无处不在啊！从手机里的智能助手，到各种推荐算法，
            再到现在热门的ChatGPT，感觉我们的生活已经被AI包围了。
            不过话说回来，这些技术的发展确实给我们带来了很多便利。
            比如说，现在写个报告、做个总结，AI都能帮上忙。但是呢，
            我们也要理性看待，AI虽然厉害，但还是需要人类的智慧来指导的。
            """,
            
            "english_news_style": """
            Breaking developments in global technology markets have captured investor attention 
            as major tech companies report stronger-than-expected quarterly earnings. 
            Industry analysts point to increased adoption of artificial intelligence solutions 
            and cloud computing services as key growth drivers. Market sentiment remains optimistic 
            despite ongoing supply chain challenges and regulatory uncertainties. 
            Leading technology firms continue to invest heavily in research and development, 
            positioning themselves for the next wave of digital transformation.
            """
        }
    
    def run_comprehensive_tests(self) -> Dict[str, Any]:
        """运行完整测试套件"""
        print("🚀 开始执行智能新闻系统综合测试")
        print("=" * 60)
        
        self.start_time = datetime.now()
        
        try:
            # 阶段1: 环境准备
            print("\n📋 阶段1: 环境准备")
            if not self._prepare_test_environment():
                return self._generate_test_report(early_exit=True)
            
            # 阶段2: 单元测试
            print("\n🔧 阶段2: 单元测试")
            self._run_unit_tests()
            
            # 阶段3: 集成测试  
            print("\n⚙️ 阶段3: 集成测试")
            self._run_integration_tests()
            
            # 阶段4: API测试
            print("\n🌐 阶段4: API测试")
            self._run_api_tests()
            
            # 阶段5: 端到端测试
            print("\n🔄 阶段5: 端到端测试")
            self._run_e2e_tests()
            
            # 阶段6: 性能测试
            print("\n📊 阶段6: 性能测试")
            self._run_performance_tests()
            
            # 阶段7: 质量评估
            print("\n✨ 阶段7: 质量评估")
            self._run_quality_tests()
            
            return self._generate_test_report()
            
        except Exception as e:
            logger.error(f"Test execution error: {e}")
            return self._generate_test_report(error=str(e))
        
        finally:
            self._cleanup_test_environment()
    
    def _prepare_test_environment(self) -> bool:
        """准备测试环境"""
        print("  🔍 检查系统依赖...")
        
        # 检查Python版本
        if not self._check_python_version():
            return False
        
        # 检查配置文件
        print("  📄 验证配置文件...")
        if not self._validate_config_files():
            return False
        
        # 启动服务器
        print("  🚀 启动测试服务器...")
        if not self._start_test_server():
            return False
        
        # 等待服务就绪
        print("  ⏳ 等待服务就绪...")
        if not self._wait_for_server_ready():
            return False
        
        print("  ✅ 测试环境准备完成")
        return True
    
    def _run_unit_tests(self):
        """运行单元测试"""
        
        # TC_A1_001: RSS配置文件加载测试
        result = self._test_rss_config_loading()
        self.test_results.append(result)
        
        # TC_A2_001: 状态模型测试
        result = self._test_state_model()
        self.test_results.append(result)
        
        # 工作流编译测试
        result = self._test_workflow_compilation()
        self.test_results.append(result)
        
        print(f"  ✅ 单元测试完成 - {self._get_pass_count('unit')}/{self._get_total_count('unit')} 通过")
    
    def _run_integration_tests(self):
        """运行集成测试"""
        
        # TC_B2_001: RSS解析功能测试
        result = self._test_rss_parsing()
        self.test_results.append(result)
        
        # 基础组件协作测试
        result = self._test_component_integration()
        self.test_results.append(result)
        
        print(f"  ✅ 集成测试完成 - {self._get_pass_count('integration')}/{self._get_total_count('integration')} 通过")
    
    def _run_api_tests(self):
        """运行API测试"""
        
        # TC_C1_001: 健康检查API测试
        result = self._test_health_api()
        self.test_results.append(result)
        
        # TC_C2_001: 参考文案分析API测试
        result = self._test_analysis_api()
        self.test_results.append(result)
        
        # RSS状态API测试
        result = self._test_rss_status_api()
        self.test_results.append(result)
        
        # 模板API测试
        result = self._test_templates_api()
        self.test_results.append(result)
        
        print(f"  ✅ API测试完成 - {self._get_pass_count('api')}/{self._get_total_count('api')} 通过")
    
    def _run_e2e_tests(self):
        """运行端到端测试"""
        
        # TC_D1_001: 正式新闻风格创作
        result = self._test_formal_news_creation()
        self.test_results.append(result)
        
        # TC_D2_001: 对话式新闻风格创作
        result = self._test_conversational_news_creation()
        self.test_results.append(result)
        
        # TC_D3_001: 英文新闻创作
        result = self._test_english_news_creation()
        self.test_results.append(result)
        
        print(f"  ✅ 端到端测试完成 - {self._get_pass_count('e2e')}/{self._get_total_count('e2e')} 通过")
    
    def _run_performance_tests(self):
        """运行性能测试"""
        
        # 基础性能测试
        result = self._test_basic_performance()
        self.test_results.append(result)
        
        # API响应时间测试
        result = self._test_api_performance()
        self.test_results.append(result)
        
        print(f"  ✅ 性能测试完成 - {self._get_pass_count('performance')}/{self._get_total_count('performance')} 通过")
    
    def _run_quality_tests(self):
        """运行质量评估测试"""
        
        # 内容质量自动评估
        result = self._test_content_quality()
        self.test_results.append(result)
        
        print(f"  ✅ 质量测试完成 - {self._get_pass_count('quality')}/{self._get_total_count('quality')} 通过")
    
    # ==================== 具体测试实现 ====================
    
    def _test_rss_config_loading(self) -> TestResult:
        """TC_A1_001: RSS配置文件加载测试"""
        start_time = time.time()
        try:
            from core.workflow.rss_parser import ComprehensiveRSSParser
            
            parser = ComprehensiveRSSParser()
            stats = parser.get_source_statistics()
            
            duration = time.time() - start_time
            
            if stats["total_sources"] >= 100:  # 期望至少100个源
                return TestResult(
                    test_id="TC_A1_001",
                    test_name="RSS配置文件加载测试",
                    category="unit",
                    status="PASS",
                    duration=duration,
                    details={
                        "total_sources": stats["total_sources"],
                        "categories": stats["categories"],
                        "config_file_loaded": True
                    }
                )
            else:
                return TestResult(
                    test_id="TC_A1_001",
                    test_name="RSS配置文件加载测试", 
                    category="unit",
                    status="FAIL",
                    duration=duration,
                    details=stats,
                    error_message=f"RSS源数量不足: {stats['total_sources']}"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_A1_001",
                test_name="RSS配置文件加载测试",
                category="unit", 
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_state_model(self) -> TestResult:
        """TC_A2_001: 状态模型测试"""
        start_time = time.time()
        try:
            from core.models.smart_workflow_state import SmartWorkflowState
            
            # 创建状态实例
            state = SmartWorkflowState(
                reference_text="测试参考文案",
                target_language="Chinese",
                task_id="test_task"
            )
            
            # 测试状态更新
            state.update_phase("reference_analysis", "processing")
            state.record_processing_time("reference_analysis", 1.5)
            stats = state.get_statistics()
            
            duration = time.time() - start_time
            
            return TestResult(
                test_id="TC_A2_001",
                test_name="状态模型测试",
                category="unit",
                status="PASS",
                duration=duration,
                details={
                    "state_created": True,
                    "phase_update_works": True,
                    "statistics_generated": bool(stats),
                    "processing_times": state.processing_times
                }
            )
            
        except Exception as e:
            return TestResult(
                test_id="TC_A2_001", 
                test_name="状态模型测试",
                category="unit",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_workflow_compilation(self) -> TestResult:
        """工作流编译测试"""
        start_time = time.time()
        try:
            from core.workflow.smart_news_workflow import SmartNewsWorkflow
            
            workflow = SmartNewsWorkflow()
            graph = workflow.create_smart_workflow()
            app = graph.compile()
            
            duration = time.time() - start_time
            
            return TestResult(
                test_id="TC_A3_001",
                test_name="工作流编译测试",
                category="unit",
                status="PASS",
                duration=duration,
                details={
                    "workflow_created": True,
                    "graph_compiled": True,
                    "app_ready": app is not None
                }
            )
            
        except Exception as e:
            return TestResult(
                test_id="TC_A3_001",
                test_name="工作流编译测试", 
                category="unit",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_rss_parsing(self) -> TestResult:
        """TC_B2_001: RSS解析功能测试"""
        start_time = time.time()
        try:
            from core.workflow.rss_parser import ComprehensiveRSSParser
            
            parser = ComprehensiveRSSParser()
            
            # 解析前5个源进行测试
            news, stats = parser.parse_all_sources(max_sources=5, max_workers=3)
            
            duration = time.time() - start_time
            
            if len(news) > 0 and stats["success_rate"] > 0.5:
                return TestResult(
                    test_id="TC_B2_001",
                    test_name="RSS解析功能测试",
                    category="integration",
                    status="PASS", 
                    duration=duration,
                    details={
                        "news_found": len(news),
                        "sources_attempted": stats["total_sources"],
                        "success_rate": stats["success_rate"],
                        "parsing_time": stats["total_parsing_time"]
                    }
                )
            else:
                return TestResult(
                    test_id="TC_B2_001",
                    test_name="RSS解析功能测试",
                    category="integration",
                    status="FAIL",
                    duration=duration,
                    details=stats,
                    error_message="RSS解析成功率过低或未找到新闻"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_B2_001",
                test_name="RSS解析功能测试",
                category="integration",
                status="ERROR", 
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_component_integration(self) -> TestResult:
        """基础组件协作测试"""
        start_time = time.time()
        try:
            from core.workflow.smart_news_workflow import SmartNewsWorkflow
            from core.models.smart_workflow_state import SmartWorkflowState
            
            workflow = SmartNewsWorkflow()
            
            # 创建测试状态
            test_state = SmartWorkflowState(
                reference_text=self.test_data["formal_news_style"],
                target_language="Chinese",
                max_news_sources=3
            )
            
            # 测试参考分析阶段
            test_state = workflow.analyze_reference_content(test_state)
            analysis_success = not bool(test_state.error)
            
            # 测试RSS解析阶段
            if analysis_success:
                test_state = workflow.parse_all_rss_sources(test_state)
                rss_success = not bool(test_state.error) and test_state.all_news_raw
            else:
                rss_success = False
            
            duration = time.time() - start_time
            
            if analysis_success and rss_success:
                return TestResult(
                    test_id="TC_B3_001",
                    test_name="基础组件协作测试",
                    category="integration",
                    status="PASS",
                    duration=duration,
                    details={
                        "reference_analysis": analysis_success,
                        "rss_parsing": rss_success,
                        "news_count": len(test_state.all_news_raw) if test_state.all_news_raw else 0
                    }
                )
            else:
                return TestResult(
                    test_id="TC_B3_001",
                    test_name="基础组件协作测试",
                    category="integration", 
                    status="FAIL",
                    duration=duration,
                    details={
                        "reference_analysis": analysis_success,
                        "rss_parsing": rss_success
                    },
                    error_message=test_state.error or "组件协作失败"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_B3_001",
                test_name="基础组件协作测试",
                category="integration",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_health_api(self) -> TestResult:
        """TC_C1_001: 健康检查API测试"""
        start_time = time.time()
        try:
            response = requests.get(f"{self.base_url}/api/smart_news/health", timeout=10)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                return TestResult(
                    test_id="TC_C1_001",
                    test_name="健康检查API测试",
                    category="api",
                    status="PASS",
                    duration=duration,
                    details={
                        "status_code": response.status_code,
                        "response_time": response.elapsed.total_seconds(),
                        "service_status": data.get("status"),
                        "components": data.get("components", {})
                    }
                )
            else:
                return TestResult(
                    test_id="TC_C1_001",
                    test_name="健康检查API测试", 
                    category="api",
                    status="FAIL",
                    duration=duration,
                    details={"status_code": response.status_code},
                    error_message=f"HTTP {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_C1_001",
                test_name="健康检查API测试",
                category="api",
                status="ERROR",
                duration=time.time() - start_time, 
                details={},
                error_message=str(e)
            )
    
    def _test_analysis_api(self) -> TestResult:
        """TC_C2_001: 参考文案分析API测试"""
        start_time = time.time()
        try:
            test_data = {
                "reference_text": self.test_data["formal_news_style"],
                "analysis_depth": "comprehensive"
            }
            
            response = requests.post(
                f"{self.base_url}/api/smart_news/analyze",
                json=test_data,
                timeout=60
            )
            
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                analysis_result = data.get("analysis_result", {})
                confidence = data.get("analysis_confidence", 0)
                
                return TestResult(
                    test_id="TC_C2_001",
                    test_name="参考文案分析API测试",
                    category="api", 
                    status="PASS",
                    duration=duration,
                    details={
                        "status_code": response.status_code,
                        "response_time": response.elapsed.total_seconds(),
                        "analysis_confidence": confidence,
                        "core_topics_count": len(analysis_result.get("core_topics", [])),
                        "key_entities_count": len(analysis_result.get("key_entities", [])),
                        "recommendations_count": len(data.get("recommendations", []))
                    }
                )
            else:
                return TestResult(
                    test_id="TC_C2_001",
                    test_name="参考文案分析API测试",
                    category="api",
                    status="FAIL",
                    duration=duration,
                    details={"status_code": response.status_code},
                    error_message=f"HTTP {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_C2_001", 
                test_name="参考文案分析API测试",
                category="api",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_rss_status_api(self) -> TestResult:
        """RSS状态API测试"""
        start_time = time.time()
        try:
            response = requests.get(f"{self.base_url}/api/smart_news/sources/status", timeout=120)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                source_stats = data.get("source_statistics", {})
                health_check = data.get("health_check", {})
                
                return TestResult(
                    test_id="TC_C3_001",
                    test_name="RSS状态API测试",
                    category="api",
                    status="PASS",
                    duration=duration,
                    details={
                        "status_code": response.status_code,
                        "response_time": response.elapsed.total_seconds(),
                        "total_sources": source_stats.get("total_sources", 0),
                        "test_success_rate": health_check.get("test_success_rate", 0),
                        "test_news_found": health_check.get("test_news_found", 0)
                    }
                )
            else:
                return TestResult(
                    test_id="TC_C3_001",
                    test_name="RSS状态API测试",
                    category="api", 
                    status="FAIL",
                    duration=duration,
                    details={"status_code": response.status_code},
                    error_message=f"HTTP {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_C3_001",
                test_name="RSS状态API测试",
                category="api",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_templates_api(self) -> TestResult:
        """模板API测试"""
        start_time = time.time()
        try:
            response = requests.get(f"{self.base_url}/api/smart_news/templates", timeout=10)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                templates = data.get("available_templates", {})
                
                return TestResult(
                    test_id="TC_C4_001", 
                    test_name="模板API测试",
                    category="api",
                    status="PASS",
                    duration=duration,
                    details={
                        "status_code": response.status_code,
                        "response_time": response.elapsed.total_seconds(),
                        "template_count": len(templates),
                        "template_names": list(templates.keys())
                    }
                )
            else:
                return TestResult(
                    test_id="TC_C4_001",
                    test_name="模板API测试",
                    category="api",
                    status="FAIL",
                    duration=duration,
                    details={"status_code": response.status_code},
                    error_message=f"HTTP {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_C4_001",
                test_name="模板API测试",
                category="api",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_formal_news_creation(self) -> TestResult:
        """TC_D1_001: 正式新闻风格创作"""
        return self._test_news_creation_template(
            "TC_D1_001", 
            "正式新闻风格创作",
            self.test_data["formal_news_style"],
            "Chinese"
        )
    
    def _test_conversational_news_creation(self) -> TestResult:
        """TC_D2_001: 对话式新闻风格创作"""
        return self._test_news_creation_template(
            "TC_D2_001",
            "对话式新闻风格创作", 
            self.test_data["conversational_style"],
            "Chinese"
        )
    
    def _test_english_news_creation(self) -> TestResult:
        """TC_D3_001: 英文新闻创作"""
        return self._test_news_creation_template(
            "TC_D3_001",
            "英文新闻创作",
            self.test_data["english_news_style"], 
            "English"
        )
    
    def _test_news_creation_template(self, test_id: str, test_name: str, reference_text: str, language: str) -> TestResult:
        """新闻创作测试模板"""
        start_time = time.time()
        try:
            test_data = {
                "reference_text": reference_text,
                "target_language": language,
                "max_news_sources": 8,  # 限制源数量以加快测试
                "quality_threshold": 0.6
            }
            
            # 发起请求但只监听前几个响应
            response = requests.post(
                f"{self.base_url}/api/smart_news/create",
                json=test_data,
                timeout=180,  # 3分钟超时
                stream=True
            )
            
            if response.status_code == 200:
                # 监听流式响应
                phases_completed = []
                final_result = None
                lines_processed = 0
                max_lines = 30  # 限制监听的行数
                
                for line in response.iter_lines(decode_unicode=True):
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])
                            
                            if 'current_phase' in data:
                                phase = data['current_phase']
                                if phase not in phases_completed:
                                    phases_completed.append(phase)
                            
                            if data.get('status') == 'completed':
                                final_result = data.get('result', {})
                                break
                            elif data.get('status') == 'error':
                                error_msg = data.get('error', 'Unknown error')
                                raise Exception(f"Workflow error: {error_msg}")
                            
                            lines_processed += 1
                            if lines_processed >= max_lines:
                                # 达到最大监听行数，认为测试成功（流式响应正常工作）
                                break
                                
                        except json.JSONDecodeError:
                            continue
                
                duration = time.time() - start_time
                
                # 判断测试是否成功
                success = len(phases_completed) >= 3  # 至少完成3个阶段
                
                return TestResult(
                    test_id=test_id,
                    test_name=test_name,
                    category="e2e",
                    status="PASS" if success else "FAIL",
                    duration=duration,
                    details={
                        "streaming_response": True,
                        "phases_completed": phases_completed,
                        "lines_processed": lines_processed,
                        "final_result_available": final_result is not None,
                        "language": language
                    },
                    error_message=None if success else "未完成足够的处理阶段"
                )
            else:
                return TestResult(
                    test_id=test_id, 
                    test_name=test_name,
                    category="e2e",
                    status="FAIL",
                    duration=time.time() - start_time,
                    details={"status_code": response.status_code},
                    error_message=f"HTTP {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return TestResult(
                test_id=test_id,
                test_name=test_name,
                category="e2e",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_basic_performance(self) -> TestResult:
        """基础性能测试"""
        start_time = time.time()
        try:
            import psutil
            
            # 获取系统性能指标
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            # 测试多个API的响应时间
            api_times = []
            
            # 健康检查API
            health_start = time.time()
            requests.get(f"{self.base_url}/api/smart_news/health", timeout=10)
            api_times.append(time.time() - health_start)
            
            # 模板API
            template_start = time.time()
            requests.get(f"{self.base_url}/api/smart_news/templates", timeout=10)
            api_times.append(time.time() - template_start)
            
            avg_response_time = sum(api_times) / len(api_times)
            duration = time.time() - start_time
            
            # 性能评分
            performance_score = "EXCELLENT"
            if cpu_percent > 80 or memory.percent > 80 or avg_response_time > 2:
                performance_score = "POOR"
            elif cpu_percent > 60 or memory.percent > 60 or avg_response_time > 1:
                performance_score = "ACCEPTABLE" 
            elif cpu_percent > 40 or memory.percent > 40 or avg_response_time > 0.5:
                performance_score = "GOOD"
            
            return TestResult(
                test_id="TC_E1_001",
                test_name="基础性能测试",
                category="performance",
                status="PASS",
                duration=duration,
                details={
                    "cpu_usage": cpu_percent,
                    "memory_usage": memory.percent, 
                    "avg_api_response_time": avg_response_time,
                    "performance_score": performance_score,
                    "api_response_times": api_times
                }
            )
            
        except Exception as e:
            return TestResult(
                test_id="TC_E1_001",
                test_name="基础性能测试",
                category="performance",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_api_performance(self) -> TestResult:
        """API响应时间测试"""
        start_time = time.time()
        try:
            # 测试分析API的性能
            test_data = {
                "reference_text": self.test_data["formal_news_style"][:500],  # 缩短文本以加快测试
                "analysis_depth": "standard"
            }
            
            api_start = time.time()
            response = requests.post(
                f"{self.base_url}/api/smart_news/analyze",
                json=test_data,
                timeout=60
            )
            api_duration = time.time() - api_start
            
            duration = time.time() - start_time
            
            if response.status_code == 200:
                # API性能评估
                if api_duration < 10:
                    performance_level = "EXCELLENT"
                elif api_duration < 20:
                    performance_level = "GOOD"
                elif api_duration < 30:
                    performance_level = "ACCEPTABLE"
                else:
                    performance_level = "POOR"
                
                return TestResult(
                    test_id="TC_E2_001",
                    test_name="API响应时间测试",
                    category="performance",
                    status="PASS",
                    duration=duration,
                    details={
                        "analysis_api_time": api_duration,
                        "performance_level": performance_level,
                        "response_size_bytes": len(response.content)
                    }
                )
            else:
                return TestResult(
                    test_id="TC_E2_001",
                    test_name="API响应时间测试",
                    category="performance",
                    status="FAIL",
                    duration=duration,
                    details={"status_code": response.status_code},
                    error_message=f"API调用失败: HTTP {response.status_code}"
                )
                
        except Exception as e:
            return TestResult(
                test_id="TC_E2_001",
                test_name="API响应时间测试", 
                category="performance",
                status="ERROR",
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    def _test_content_quality(self) -> TestResult:
        """内容质量自动评估测试"""
        start_time = time.time()
        try:
            # 这里实施简化的质量评估
            # 在实际实现中，可以使用更复杂的质量评估算法
            
            quality_scores = []
            
            # 测试不同类型内容的分析质量
            for style_name, reference_text in self.test_data.items():
                test_data = {
                    "reference_text": reference_text,
                    "analysis_depth": "comprehensive"
                }
                
                response = requests.post(
                    f"{self.base_url}/api/smart_news/analyze", 
                    json=test_data,
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    confidence = data.get("analysis_confidence", 0)
                    quality_scores.append(confidence)
            
            avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
            duration = time.time() - start_time
            
            # 质量评估
            if avg_quality >= 0.8:
                quality_level = "EXCELLENT"
                status = "PASS"
            elif avg_quality >= 0.7:
                quality_level = "GOOD"
                status = "PASS"
            elif avg_quality >= 0.6:
                quality_level = "ACCEPTABLE"
                status = "PASS"
            else:
                quality_level = "POOR"
                status = "FAIL"
            
            return TestResult(
                test_id="TC_F1_001",
                test_name="内容质量自动评估测试",
                category="quality",
                status=status,
                duration=duration,
                details={
                    "average_quality_score": avg_quality,
                    "quality_level": quality_level,
                    "individual_scores": quality_scores,
                    "styles_tested": list(self.test_data.keys())
                }
            )
            
        except Exception as e:
            return TestResult(
                test_id="TC_F1_001",
                test_name="内容质量自动评估测试",
                category="quality",
                status="ERROR", 
                duration=time.time() - start_time,
                details={},
                error_message=str(e)
            )
    
    # ==================== 辅助方法 ====================
    
    def _check_python_version(self) -> bool:
        """检查Python版本"""
        version = sys.version_info
        if version >= (3, 8):
            print(f"    ✓ Python版本: {version.major}.{version.minor}.{version.micro}")
            return True
        else:
            print(f"    ❌ Python版本过低: {version.major}.{version.minor}.{version.micro} (需要3.8+)")
            return False
    
    def _validate_config_files(self) -> bool:
        """验证配置文件"""
        config_files = [
            "config/rss.json",
            "config/reference_scripts.json"
        ]
        
        for config_file in config_files:
            if not os.path.exists(config_file):
                print(f"    ❌ 配置文件不存在: {config_file}")
                return False
            
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    json.load(f)
                print(f"    ✓ {config_file}")
            except json.JSONDecodeError as e:
                print(f"    ❌ 配置文件格式错误 {config_file}: {e}")
                return False
        
        return True
    
    def _start_test_server(self) -> bool:
        """启动测试服务器"""
        try:
            # 检查端口是否已被占用
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                result = s.connect_ex((self.host, self.port))
                if result == 0:
                    print(f"    ℹ️  端口 {self.port} 已被占用，使用现有服务")
                    return True
            
            # 启动新服务器
            cmd = [sys.executable, "main.py", "--port", str(self.port)]
            self.server_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.path.dirname(os.path.dirname(__file__))
            )
            
            print(f"    ✓ 服务器进程已启动 (PID: {self.server_process.pid})")
            return True
            
        except Exception as e:
            print(f"    ❌ 启动服务器失败: {e}")
            return False
    
    def _wait_for_server_ready(self, max_wait: int = 60) -> bool:
        """等待服务器就绪"""
        for i in range(max_wait):
            try:
                response = requests.get(f"{self.base_url}/", timeout=2)
                if response.status_code == 200:
                    print(f"    ✓ 服务器已就绪 ({i+1}秒)")
                    return True
            except:
                pass
            
            time.sleep(1)
            if (i + 1) % 10 == 0:
                print(f"    ⏳ 等待中... ({i+1}/{max_wait}秒)")
        
        print(f"    ❌ 服务器启动超时 ({max_wait}秒)")
        return False
    
    def _cleanup_test_environment(self):
        """清理测试环境"""
        if self.server_process:
            try:
                self.server_process.terminate()
                self.server_process.wait(timeout=10)
                print("  ✅ 服务器进程已关闭")
            except:
                self.server_process.kill()
                print("  ⚠️  强制关闭服务器进程")
    
    def _get_pass_count(self, category: str) -> int:
        """获取指定类别的通过数量"""
        return len([r for r in self.test_results if r.category == category and r.status == "PASS"])
    
    def _get_total_count(self, category: str) -> int:
        """获取指定类别的总测试数量"""
        return len([r for r in self.test_results if r.category == category])
    
    def _generate_test_report(self, early_exit: bool = False, error: str = None) -> Dict[str, Any]:
        """生成测试报告"""
        end_time = datetime.now()
        total_duration = (end_time - self.start_time).total_seconds() if self.start_time else 0
        
        # 统计结果
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r.status == "PASS"])
        failed_tests = len([r for r in self.test_results if r.status == "FAIL"])
        error_tests = len([r for r in self.test_results if r.status == "ERROR"])
        success_rate = (passed_tests / total_tests) if total_tests > 0 else 0
        
        # 按类别统计
        categories = {}
        for category in ["unit", "integration", "api", "e2e", "performance", "quality"]:
            category_results = [r for r in self.test_results if r.category == category]
            category_passed = len([r for r in category_results if r.status == "PASS"])
            categories[category] = {
                "total": len(category_results),
                "passed": category_passed,
                "failed": len([r for r in category_results if r.status == "FAIL"]),
                "errors": len([r for r in category_results if r.status == "ERROR"]),
                "success_rate": (category_passed / len(category_results)) if category_results else 0
            }
        
        # 确定总体状态
        if early_exit or error:
            overall_status = "FAILED"
        elif success_rate >= 0.95:
            overall_status = "EXCELLENT"
        elif success_rate >= 0.85:
            overall_status = "GOOD"
        elif success_rate >= 0.70:
            overall_status = "ACCEPTABLE"
        else:
            overall_status = "POOR"
        
        report = {
            "timestamp": end_time.isoformat(),
            "test_execution_summary": {
                "overall_status": overall_status,
                "total_duration_seconds": total_duration,
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": failed_tests,
                "error_tests": error_tests,
                "success_rate": success_rate,
                "early_exit": early_exit,
                "error": error
            },
            "category_breakdown": categories,
            "detailed_results": [asdict(result) for result in self.test_results],
            "performance_summary": self._get_performance_summary(),
            "recommendations": self._generate_recommendations()
        }
        
        return report
    
    def _get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        perf_results = [r for r in self.test_results if r.category == "performance"]
        if not perf_results:
            return {"message": "No performance data available"}
        
        api_times = []
        for result in perf_results:
            if "avg_api_response_time" in result.details:
                api_times.append(result.details["avg_api_response_time"])
        
        return {
            "performance_tests_run": len(perf_results),
            "average_api_response_time": sum(api_times) / len(api_times) if api_times else 0,
            "performance_issues_found": len([r for r in perf_results if "POOR" in str(r.details)])
        }
    
    def _generate_recommendations(self) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        # 基于测试结果生成建议
        failed_count = len([r for r in self.test_results if r.status == "FAIL"])
        error_count = len([r for r in self.test_results if r.status == "ERROR"])
        
        if failed_count > 0:
            recommendations.append(f"发现{failed_count}个功能测试失败，建议重点修复这些问题")
        
        if error_count > 0:
            recommendations.append(f"发现{error_count}个测试异常，建议检查系统稳定性")
        
        # 检查性能问题
        perf_results = [r for r in self.test_results if r.category == "performance"]
        poor_perf = [r for r in perf_results if "POOR" in str(r.details)]
        if poor_perf:
            recommendations.append("发现性能问题，建议进行性能优化")
        
        # 检查质量问题
        quality_results = [r for r in self.test_results if r.category == "quality"]
        if quality_results:
            avg_quality = sum(r.details.get("average_quality_score", 0) for r in quality_results) / len(quality_results)
            if avg_quality < 0.7:
                recommendations.append("内容质量评分较低，建议改进内容生成算法")
        
        if not recommendations:
            recommendations.append("所有测试表现良好，系统已就绪部署")
        
        return recommendations


def main():
    """主测试函数"""
    print("🎯 智能新闻系统综合测试执行器")
    print("=" * 60)
    
    executor = ComprehensiveTestExecutor()
    
    try:
        # 运行完整测试套件
        test_report = executor.run_comprehensive_tests()
        
        # 保存测试报告
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"comprehensive_test_report_{timestamp}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(test_report, f, ensure_ascii=False, indent=2)
        
        # 输出测试结果摘要
        print("\n" + "=" * 60)
        print("📋 测试执行完成")
        print("=" * 60)
        
        summary = test_report["test_execution_summary"]
        print(f"📊 总体状态: {summary['overall_status']}")
        print(f"⏱️  总耗时: {summary['total_duration_seconds']:.1f}秒")
        print(f"🎯 成功率: {summary['success_rate']:.1%}")
        print(f"✅ 通过: {summary['passed_tests']}")
        print(f"❌ 失败: {summary['failed_tests']}")
        print(f"💥 异常: {summary['error_tests']}")
        
        print(f"\n📋 详细测试报告已保存: {report_file}")
        
        # 输出建议
        if test_report["recommendations"]:
            print("\n💡 改进建议:")
            for i, rec in enumerate(test_report["recommendations"], 1):
                print(f"   {i}. {rec}")
        
        # 根据测试结果返回退出码
        if summary["overall_status"] in ["EXCELLENT", "GOOD"]:
            print(f"\n🎉 测试完成！系统状态: {summary['overall_status']}")
            return 0
        else:
            print(f"\n⚠️  测试发现问题，系统状态: {summary['overall_status']}")
            return 1
    
    except KeyboardInterrupt:
        print("\n\n⛔ 测试被用户中断")
        return 2
    
    except Exception as e:
        print(f"\n💥 测试执行异常: {e}")
        return 3


if __name__ == "__main__":
    exit(main())