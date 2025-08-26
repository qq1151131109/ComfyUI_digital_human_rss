#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deploy and Test Script
部署和测试脚本 - 完整的系统部署、测试和验证流程
"""
import os
import sys
import json
import time
import requests
import subprocess
from datetime import datetime
from typing import Dict, Any

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.logger.logger_config import get_logger

logger = get_logger("deploy_test")


class SystemDeployer:
    """系统部署器"""
    
    def __init__(self, host: str = "localhost", port: int = 9101):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.server_process = None
        
    def deploy_system(self) -> bool:
        """部署系统"""
        print("🚀 开始系统部署流程")
        print("=" * 50)
        
        try:
            # 1. 检查环境依赖
            print("1️⃣ 检查环境依赖...")
            if not self._check_dependencies():
                return False
            
            # 2. 验证配置文件
            print("\n2️⃣ 验证配置文件...")
            if not self._validate_config_files():
                return False
            
            # 3. 启动服务器
            print("\n3️⃣ 启动服务器...")
            if not self._start_server():
                return False
            
            # 4. 等待服务就绪
            print("\n4️⃣ 等待服务就绪...")
            if not self._wait_for_server():
                return False
            
            print("\n✅ 系统部署完成！")
            return True
            
        except Exception as e:
            print(f"❌ 部署失败: {e}")
            return False
    
    def run_comprehensive_tests(self) -> Dict[str, Any]:
        """运行综合测试"""
        print("\n🧪 开始综合测试流程")
        print("=" * 50)
        
        test_results = {
            "timestamp": datetime.now().isoformat(),
            "tests": {},
            "overall_status": "unknown"
        }
        
        # 测试用例定义
        test_cases = [
            ("服务健康检查", self._test_health_check),
            ("API端点可用性", self._test_api_endpoints),
            ("参考文案分析", self._test_reference_analysis),
            ("RSS源状态", self._test_rss_status),
            ("模板获取", self._test_templates),
            ("智能新闻创作", self._test_smart_news_creation),
            ("性能基准", self._test_performance_benchmark)
        ]
        
        passed_tests = 0
        total_tests = len(test_cases)
        
        for test_name, test_func in test_cases:
            print(f"\n🔍 {test_name}")
            print("-" * 30)
            
            try:
                start_time = time.time()
                result = test_func()
                duration = time.time() - start_time
                
                if result["success"]:
                    print(f"✅ 通过 (耗时: {duration:.2f}s)")
                    passed_tests += 1
                    test_results["tests"][test_name] = {
                        "status": "PASS",
                        "duration": duration,
                        "details": result
                    }
                else:
                    print(f"❌ 失败: {result.get('error', '未知错误')}")
                    test_results["tests"][test_name] = {
                        "status": "FAIL",
                        "duration": duration,
                        "error": result.get('error', '未知错误')
                    }
                    
            except Exception as e:
                print(f"💥 异常: {e}")
                test_results["tests"][test_name] = {
                    "status": "ERROR",
                    "error": str(e)
                }
        
        # 计算整体状态
        success_rate = passed_tests / total_tests
        if success_rate >= 0.9:
            test_results["overall_status"] = "EXCELLENT"
        elif success_rate >= 0.8:
            test_results["overall_status"] = "GOOD"
        elif success_rate >= 0.7:
            test_results["overall_status"] = "ACCEPTABLE"
        else:
            test_results["overall_status"] = "POOR"
        
        test_results["summary"] = {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": total_tests - passed_tests,
            "success_rate": success_rate
        }
        
        print(f"\n📊 测试总结: {passed_tests}/{total_tests} 通过 (成功率: {success_rate:.1%})")
        print(f"🏆 整体评级: {test_results['overall_status']}")
        
        return test_results
    
    def cleanup(self):
        """清理资源"""
        print("\n🧹 清理系统资源...")
        if self.server_process:
            try:
                self.server_process.terminate()
                self.server_process.wait(timeout=10)
                print("✅ 服务器进程已关闭")
            except:
                self.server_process.kill()
                print("⚠️ 强制关闭服务器进程")
    
    def _check_dependencies(self) -> bool:
        """检查环境依赖"""
        try:
            # 检查Python版本
            python_version = sys.version_info
            if python_version < (3, 8):
                print(f"❌ Python版本过低: {python_version}, 需要3.8+")
                return False
            print(f"✓ Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
            
            # 检查关键包
            required_packages = [
                "fastapi", "uvicorn", "pydantic", "langchain", 
                "feedparser", "aiohttp", "psutil"
            ]
            
            for package in required_packages:
                try:
                    __import__(package)
                    print(f"✓ {package}")
                except ImportError:
                    print(f"❌ 缺少依赖包: {package}")
                    return False
            
            return True
            
        except Exception as e:
            print(f"❌ 依赖检查异常: {e}")
            return False
    
    def _validate_config_files(self) -> bool:
        """验证配置文件"""
        try:
            config_files = [
                "config/rss.json",
                "config/reference_scripts.json"
            ]
            
            for config_file in config_files:
                if not os.path.exists(config_file):
                    print(f"❌ 配置文件不存在: {config_file}")
                    return False
                
                try:
                    with open(config_file, 'r', encoding='utf-8') as f:
                        json.load(f)
                    print(f"✓ {config_file}")
                except json.JSONDecodeError as e:
                    print(f"❌ 配置文件格式错误 {config_file}: {e}")
                    return False
            
            return True
            
        except Exception as e:
            print(f"❌ 配置验证异常: {e}")
            return False
    
    def _start_server(self) -> bool:
        """启动服务器"""
        try:
            # 检查端口是否被占用
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                result = s.connect_ex((self.host, self.port))
                if result == 0:
                    print(f"⚠️ 端口 {self.port} 已被占用，尝试使用现有服务")
                    return True
            
            # 启动新的服务器进程
            cmd = [
                sys.executable, "main.py", 
                "--port", str(self.port)
            ]
            
            self.server_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.path.dirname(os.path.dirname(__file__))
            )
            
            print(f"✓ 服务器进程已启动 (PID: {self.server_process.pid})")
            return True
            
        except Exception as e:
            print(f"❌ 启动服务器失败: {e}")
            return False
    
    def _wait_for_server(self, max_wait: int = 30) -> bool:
        """等待服务器就绪"""
        print(f"等待服务器启动 (最多等待 {max_wait}秒)...")
        
        for i in range(max_wait):
            try:
                response = requests.get(f"{self.base_url}/", timeout=2)
                if response.status_code == 200:
                    print(f"✓ 服务器已就绪 ({i+1}秒)")
                    return True
            except:
                pass
            
            time.sleep(1)
            if (i + 1) % 5 == 0:
                print(f"  等待中... ({i+1}/{max_wait}秒)")
        
        print(f"❌ 服务器启动超时 ({max_wait}秒)")
        return False
    
    def _test_health_check(self) -> Dict[str, Any]:
        """测试健康检查"""
        try:
            response = requests.get(f"{self.base_url}/api/smart_news/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "response_time": response.elapsed.total_seconds(),
                    "service_status": data.get("status", "unknown"),
                    "components": data.get("components", {})
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_api_endpoints(self) -> Dict[str, Any]:
        """测试API端点可用性"""
        try:
            endpoints = [
                ("/", "GET"),
                ("/docs", "GET"),
                ("/api/smart_news/health", "GET"),
                ("/api/smart_news/templates", "GET"),
                ("/api/smart_news/sources/status", "GET")
            ]
            
            results = {}
            all_success = True
            
            for endpoint, method in endpoints:
                try:
                    if method == "GET":
                        response = requests.get(f"{self.base_url}{endpoint}", timeout=10)
                    
                    success = response.status_code in [200, 307]  # 307 for redirects
                    results[endpoint] = {
                        "status_code": response.status_code,
                        "success": success,
                        "response_time": response.elapsed.total_seconds()
                    }
                    
                    if not success:
                        all_success = False
                        
                except Exception as e:
                    results[endpoint] = {
                        "success": False,
                        "error": str(e)
                    }
                    all_success = False
            
            return {
                "success": all_success,
                "endpoint_results": results
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_reference_analysis(self) -> Dict[str, Any]:
        """测试参考文案分析"""
        try:
            test_data = {
                "reference_text": "今日国际新闻焦点集中在全球经济发展态势上。据最新统计数据显示，主要经济体GDP增长率呈现积极向好趋势，其中科技创新和绿色发展成为新的增长动力。专家分析认为，在数字化转型的推动下，各国经济复苏步伐正在加快，国际合作将进一步深化。",
                "analysis_depth": "comprehensive"
            }
            
            response = requests.post(
                f"{self.base_url}/api/smart_news/analyze",
                json=test_data,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "response_time": response.elapsed.total_seconds(),
                    "analysis_confidence": data.get("analysis_confidence", 0),
                    "topics_found": len(data.get("analysis_result", {}).get("core_topics", [])),
                    "recommendations_count": len(data.get("recommendations", []))
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_rss_status(self) -> Dict[str, Any]:
        """测试RSS源状态"""
        try:
            response = requests.get(f"{self.base_url}/api/smart_news/sources/status", timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                health_check = data.get("health_check", {})
                return {
                    "success": True,
                    "response_time": response.elapsed.total_seconds(),
                    "total_sources": data.get("source_statistics", {}).get("total_sources", 0),
                    "test_success_rate": health_check.get("test_success_rate", 0),
                    "test_news_found": health_check.get("test_news_found", 0)
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_templates(self) -> Dict[str, Any]:
        """测试模板获取"""
        try:
            response = requests.get(f"{self.base_url}/api/smart_news/templates", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                templates = data.get("available_templates", {})
                return {
                    "success": True,
                    "response_time": response.elapsed.total_seconds(),
                    "template_count": len(templates),
                    "template_names": list(templates.keys())
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_smart_news_creation(self) -> Dict[str, Any]:
        """测试智能新闻创作（简化版）"""
        try:
            # 注意：这里只测试请求是否能正确启动，不等待完整流程完成
            test_data = {
                "reference_text": "今日科技新闻聚焦人工智能发展。据最新研究显示，AI技术在医疗、教育、金融等领域的应用正在快速推进。专家预测，未来五年内，人工智能将成为推动经济增长的重要引擎。各国政府纷纷出台支持政策，加大对AI研发的投入。",
                "target_language": "Chinese",
                "max_news_sources": 5,  # 限制源数量以加快测试
                "quality_threshold": 0.6
            }
            
            # 发起请求但不等待完整响应（流式响应）
            response = requests.post(
                f"{self.base_url}/api/smart_news/create",
                json=test_data,
                timeout=30,
                stream=True
            )
            
            if response.status_code == 200:
                # 读取前几行响应验证流式输出
                lines_read = 0
                for line in response.iter_lines(decode_unicode=True):
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])  # 去掉 'data: ' 前缀
                            if 'task_id' in data:
                                lines_read += 1
                                if lines_read >= 3:  # 读取3行后停止
                                    break
                        except json.JSONDecodeError:
                            pass
                
                return {
                    "success": True,
                    "streaming_started": True,
                    "initial_responses": lines_read
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_performance_benchmark(self) -> Dict[str, Any]:
        """测试性能基准"""
        try:
            import psutil
            
            # 获取系统性能指标
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            # 测试基本响应时间
            start_time = time.time()
            response = requests.get(f"{self.base_url}/api/smart_news/health")
            response_time = time.time() - start_time
            
            return {
                "success": True,
                "system_cpu_usage": cpu_percent,
                "system_memory_usage": memory.percent,
                "api_response_time": response_time,
                "performance_score": self._calculate_performance_score(cpu_percent, memory.percent, response_time)
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _calculate_performance_score(self, cpu: float, memory: float, response_time: float) -> str:
        """计算性能评分"""
        score = 100
        
        if cpu > 80:
            score -= 20
        elif cpu > 60:
            score -= 10
        
        if memory > 80:
            score -= 20
        elif memory > 60:
            score -= 10
        
        if response_time > 2:
            score -= 20
        elif response_time > 1:
            score -= 10
        
        if score >= 90:
            return "EXCELLENT"
        elif score >= 80:
            return "GOOD"
        elif score >= 70:
            return "ACCEPTABLE"
        else:
            return "POOR"


def main():
    """主函数"""
    print("🎯 智能新闻系统部署和测试")
    print("=" * 60)
    
    deployer = SystemDeployer()
    
    try:
        # 部署系统
        if deployer.deploy_system():
            # 运行测试
            test_results = deployer.run_comprehensive_tests()
            
            # 保存测试报告
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_file = f"test_report_{timestamp}.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(test_results, f, ensure_ascii=False, indent=2)
            print(f"\n📋 测试报告已保存: {report_file}")
            
            # 显示最终状态
            overall_status = test_results["overall_status"]
            if overall_status in ["EXCELLENT", "GOOD"]:
                print(f"\n🎉 系统部署成功！状态: {overall_status}")
                print("✨ 智能新闻API已就绪，可以开始使用")
                print(f"📖 API文档: http://localhost:9101/docs")
            else:
                print(f"\n⚠️ 系统部署完成但存在问题，状态: {overall_status}")
                print("🔧 建议检查失败的测试项目并进行修复")
        
        else:
            print("\n❌ 系统部署失败")
            return 1
    
    except KeyboardInterrupt:
        print("\n\n⛔ 用户中断操作")
    
    except Exception as e:
        print(f"\n💥 部署测试异常: {e}")
        return 1
    
    finally:
        deployer.cleanup()
    
    return 0


if __name__ == "__main__":
    exit(main())