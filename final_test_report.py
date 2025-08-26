#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能新闻系统最终测试报告生成器
"""
import os
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple

# 设置项目根目录
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

class FinalSystemTest:
    """最终系统测试类"""
    
    def __init__(self):
        self.project_root = project_root
        self.test_results = {}
        self.load_environment()
    
    def load_environment(self):
        """加载环境变量"""
        env_file = self.project_root / ".env"
        if env_file.exists():
            with open(env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key] = value
    
    def test_project_structure(self) -> Dict[str, Any]:
        """测试项目结构完整性"""
        print("📁 测试项目结构...")
        
        required_paths = [
            "config/rss.json",
            "config/reference_scripts.json",
            "core/workflow/digital_human_workflow.py",
            "core/workflow/smart_news_workflow.py",
            "core/routers/digital_human_router.py",
            "core/routers/smart_news_router.py",
            "main.py",
            ".env"
        ]
        
        missing_files = []
        existing_files = []
        
        for path_str in required_paths:
            file_path = self.project_root / path_str
            if file_path.exists():
                existing_files.append(path_str)
                print(f"  ✅ {path_str}")
            else:
                missing_files.append(path_str)
                print(f"  ❌ {path_str}")
        
        return {
            "total_files": len(required_paths),
            "existing_files": len(existing_files),
            "missing_files": len(missing_files),
            "missing_list": missing_files,
            "success_rate": len(existing_files) / len(required_paths)
        }
    
    def test_configuration_files(self) -> Dict[str, Any]:
        """测试配置文件"""
        print("\n⚙️ 测试配置文件...")
        
        results = {"configs": {}}
        
        # 测试RSS配置
        try:
            rss_config_file = self.project_root / "config" / "rss.json"
            with open(rss_config_file, 'r', encoding='utf-8') as f:
                rss_config = json.load(f)
            
            if "news_sources" in rss_config:
                sources = rss_config["news_sources"]
                total_sources = sum(len(source_list) for source_list in sources.values())
                results["configs"]["rss"] = {
                    "status": "success",
                    "categories": len(sources),
                    "total_sources": total_sources
                }
                print(f"  ✅ RSS配置: {len(sources)}类别, {total_sources}源")
            else:
                results["configs"]["rss"] = {"status": "error", "error": "格式错误"}
                print("  ❌ RSS配置格式错误")
        except Exception as e:
            results["configs"]["rss"] = {"status": "error", "error": str(e)}
            print(f"  ❌ RSS配置失败: {e}")
        
        # 测试参考脚本配置
        try:
            ref_config_file = self.project_root / "config" / "reference_scripts.json"
            with open(ref_config_file, 'r', encoding='utf-8') as f:
                ref_config = json.load(f)
            
            results["configs"]["reference_scripts"] = {
                "status": "success",
                "styles": len(ref_config)
            }
            print(f"  ✅ 参考脚本配置: {len(ref_config)}风格")
        except Exception as e:
            results["configs"]["reference_scripts"] = {"status": "error", "error": str(e)}
            print(f"  ❌ 参考脚本配置失败: {e}")
        
        return results
    
    def test_llm_configuration(self) -> Dict[str, Any]:
        """测试LLM配置"""
        print("\n🤖 测试LLM配置...")
        
        llm_providers = {
            "OpenAI": ["OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"],
            "DeepSeek": ["DEEPSEEK_API_KEY", "DEEPSEEK_MODEL"],
            "千问": ["QWEN_API_KEY", "QWEN_BASE_URL", "QWEN_MODEL"],
            "OpenRouter": ["OPENROUTER_API_KEY", "OPENROUTER_BASE_URL"],
        }
        
        results = {"providers": {}}
        available_count = 0
        
        for provider, keys in llm_providers.items():
            has_all_keys = all(os.environ.get(key) for key in keys[:2])  # 至少需要前两个关键配置
            if has_all_keys:
                results["providers"][provider] = {"status": "available", "keys": len(keys)}
                available_count += 1
                print(f"  ✅ {provider}: 配置完整")
            else:
                missing = [key for key in keys if not os.environ.get(key)]
                results["providers"][provider] = {
                    "status": "incomplete",
                    "missing_keys": missing
                }
                print(f"  ❌ {provider}: 缺少 {', '.join(missing[:2])}")
        
        results["summary"] = {
            "total_providers": len(llm_providers),
            "available_providers": available_count,
            "availability_rate": available_count / len(llm_providers)
        }
        
        print(f"  📊 可用LLM提供商: {available_count}/{len(llm_providers)}")
        return results
    
    def test_core_modules(self) -> Dict[str, Any]:
        """测试核心模块导入"""
        print("\n📦 测试核心模块...")
        
        modules_to_test = {
            "基础模块": [
                "core.logger.logger_config",
                "core.models.smart_workflow_state",
                "core.models.content_models",
            ],
            "工作流模块": [
                "core.workflow.digital_human_workflow",
                "core.workflow.smart_news_workflow", 
                "core.workflow.reference_analyzer",
                "core.workflow.topic_clustering",
                "core.workflow.content_creator",
                "core.workflow.rss_parser",
            ],
            "API路由": [
                "core.routers.digital_human_router",
                "core.routers.smart_news_router",
            ]
        }
        
        results = {"module_groups": {}}
        total_modules = 0
        successful_imports = 0
        
        for group_name, modules in modules_to_test.items():
            print(f"\n  📂 {group_name}:")
            group_results = []
            group_success = 0
            
            for module_name in modules:
                try:
                    __import__(module_name)
                    print(f"    ✅ {module_name}")
                    group_results.append({"module": module_name, "status": "success"})
                    group_success += 1
                    successful_imports += 1
                except Exception as e:
                    print(f"    ❌ {module_name}: {str(e)[:50]}...")
                    group_results.append({"module": module_name, "status": "error", "error": str(e)})
                
                total_modules += 1
            
            results["module_groups"][group_name] = {
                "modules": group_results,
                "success_count": group_success,
                "total_count": len(modules),
                "success_rate": group_success / len(modules)
            }
        
        results["summary"] = {
            "total_modules": total_modules,
            "successful_imports": successful_imports,
            "import_success_rate": successful_imports / total_modules
        }
        
        print(f"\n  📊 模块导入总结: {successful_imports}/{total_modules} 成功")
        return results
    
    def test_system_requirements(self) -> Dict[str, Any]:
        """测试系统要求"""
        print("\n🔧 测试系统要求...")
        
        results = {"requirements": {}}
        
        # Python版本
        python_version = sys.version_info
        python_ok = python_version >= (3, 8)
        results["requirements"]["python"] = {
            "version": f"{python_version.major}.{python_version.minor}.{python_version.micro}",
            "required": "3.8+",
            "status": "ok" if python_ok else "error"
        }
        print(f"  {'✅' if python_ok else '❌'} Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
        
        # 关键包检查
        critical_packages = [
            "fastapi", "uvicorn", "pydantic", "langchain", 
            "feedparser", "requests", "aiohttp"
        ]
        
        package_results = []
        packages_ok = 0
        
        for package in critical_packages:
            try:
                __import__(package)
                package_results.append({"name": package, "status": "installed"})
                packages_ok += 1
                print(f"  ✅ {package}")
            except ImportError:
                package_results.append({"name": package, "status": "missing"})
                print(f"  ❌ {package}")
        
        results["requirements"]["packages"] = {
            "packages": package_results,
            "installed_count": packages_ok,
            "total_count": len(critical_packages),
            "success_rate": packages_ok / len(critical_packages)
        }
        
        # 环境变量检查
        required_env_vars = [
            "NEWS_FRESHNESS_DAYS",
            "MAX_WORDS_LIMIT",
            "LOG_LEVEL",
            "API_PORT"
        ]
        
        env_results = []
        env_ok = 0
        
        for var in required_env_vars:
            if os.environ.get(var):
                env_results.append({"name": var, "status": "set"})
                env_ok += 1
                print(f"  ✅ {var}")
            else:
                env_results.append({"name": var, "status": "missing"})
                print(f"  ❌ {var}")
        
        results["requirements"]["environment"] = {
            "variables": env_results,
            "set_count": env_ok,
            "total_count": len(required_env_vars),
            "success_rate": env_ok / len(required_env_vars)
        }
        
        return results
    
    def generate_deployment_readiness_assessment(self) -> Dict[str, Any]:
        """生成部署就绪状态评估"""
        print("\n🚀 生成部署就绪状态评估...")
        
        # 计算各个维度的分数
        project_score = self.test_results.get("project_structure", {}).get("success_rate", 0)
        config_score = 1.0 if len(self.test_results.get("configuration", {}).get("configs", {})) == 2 else 0.5
        llm_score = self.test_results.get("llm_configuration", {}).get("summary", {}).get("availability_rate", 0)
        modules_score = self.test_results.get("core_modules", {}).get("summary", {}).get("import_success_rate", 0)
        requirements_score = (
            self.test_results.get("system_requirements", {}).get("requirements", {}).get("packages", {}).get("success_rate", 0) +
            self.test_results.get("system_requirements", {}).get("requirements", {}).get("environment", {}).get("success_rate", 0)
        ) / 2
        
        # 加权计算总分
        weights = {
            "project_structure": 0.15,
            "configuration": 0.20,
            "llm_configuration": 0.25,
            "core_modules": 0.25,
            "system_requirements": 0.15
        }
        
        overall_score = (
            project_score * weights["project_structure"] +
            config_score * weights["configuration"] +
            llm_score * weights["llm_configuration"] +
            modules_score * weights["core_modules"] +
            requirements_score * weights["system_requirements"]
        )
        
        # 部署就绪等级
        if overall_score >= 0.9:
            readiness_level = "EXCELLENT"
            readiness_desc = "系统完全就绪，可以立即部署到生产环境"
        elif overall_score >= 0.8:
            readiness_level = "GOOD"
            readiness_desc = "系统基本就绪，建议进行简单测试后部署"
        elif overall_score >= 0.7:
            readiness_level = "ACCEPTABLE"
            readiness_desc = "系统可以部署，但建议先修复部分问题"
        elif overall_score >= 0.5:
            readiness_level = "NEEDS_IMPROVEMENT"
            readiness_desc = "系统需要改进后再部署"
        else:
            readiness_level = "NOT_READY"
            readiness_desc = "系统暂时不适合部署，需要重大修复"
        
        assessment = {
            "overall_score": overall_score,
            "readiness_level": readiness_level,
            "description": readiness_desc,
            "component_scores": {
                "project_structure": project_score,
                "configuration": config_score,
                "llm_configuration": llm_score,
                "core_modules": modules_score,
                "system_requirements": requirements_score
            },
            "recommendations": self._generate_recommendations(overall_score, {
                "project_structure": project_score,
                "configuration": config_score,
                "llm_configuration": llm_score,
                "core_modules": modules_score,
                "system_requirements": requirements_score
            })
        }
        
        print(f"  📊 整体评分: {overall_score:.2f}")
        print(f"  🎯 就绪等级: {readiness_level}")
        print(f"  📝 描述: {readiness_desc}")
        
        return assessment
    
    def _generate_recommendations(self, overall_score: float, component_scores: Dict[str, float]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if component_scores["llm_configuration"] < 0.5:
            recommendations.append("❗ 优先配置更多LLM服务提供商以提高系统可靠性")
        
        if component_scores["core_modules"] < 0.8:
            recommendations.append("🔧 修复模块导入问题，确保所有核心组件可用")
        
        if component_scores["configuration"] < 0.8:
            recommendations.append("⚙️ 检查并修复配置文件格式问题")
        
        if component_scores["system_requirements"] < 0.9:
            recommendations.append("📦 安装缺失的依赖包和设置环境变量")
        
        if overall_score >= 0.8:
            recommendations.append("✨ 系统状态良好，建议进行端到端功能测试")
        
        if overall_score >= 0.9:
            recommendations.append("🚀 系统已准备就绪，可以开始部署流程")
        
        return recommendations
    
    def run_comprehensive_test(self) -> Dict[str, Any]:
        """运行综合测试"""
        print("🎯 智能新闻系统最终测试报告")
        print("=" * 60)
        
        # 执行所有测试
        self.test_results["project_structure"] = self.test_project_structure()
        self.test_results["configuration"] = self.test_configuration_files()
        self.test_results["llm_configuration"] = self.test_llm_configuration()
        self.test_results["core_modules"] = self.test_core_modules()
        self.test_results["system_requirements"] = self.test_system_requirements()
        
        # 生成部署就绪状态评估
        self.test_results["deployment_readiness"] = self.generate_deployment_readiness_assessment()
        
        # 添加测试元数据
        self.test_results["metadata"] = {
            "test_timestamp": datetime.now().isoformat(),
            "test_version": "1.0.0",
            "project_name": "智能新闻系统",
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        }
        
        return self.test_results
    
    def save_test_report(self, results: Dict[str, Any]) -> str:
        """保存测试报告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.project_root / f"final_test_report_{timestamp}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        return str(report_file)
    
    def print_summary(self, results: Dict[str, Any]):
        """打印测试总结"""
        print("\n" + "=" * 60)
        print("📋 最终测试总结")
        print("=" * 60)
        
        readiness = results["deployment_readiness"]
        print(f"🎯 系统就绪等级: {readiness['readiness_level']}")
        print(f"📊 整体评分: {readiness['overall_score']:.2f}/1.00")
        print(f"📝 评估结果: {readiness['description']}")
        
        print("\n📈 各组件得分:")
        for component, score in readiness["component_scores"].items():
            print(f"  {component:20}: {score:.2f}")
        
        if readiness["recommendations"]:
            print("\n💡 改进建议:")
            for rec in readiness["recommendations"]:
                print(f"  {rec}")
        
        print(f"\n📄 详细报告已保存")

def main():
    """主函数"""
    tester = FinalSystemTest()
    
    # 运行综合测试
    results = tester.run_comprehensive_test()
    
    # 保存测试报告
    report_file = tester.save_test_report(results)
    print(f"报告文件: {report_file}")
    
    # 打印总结
    tester.print_summary(results)
    
    # 根据结果返回退出码
    overall_score = results["deployment_readiness"]["overall_score"]
    if overall_score >= 0.8:
        return 0
    elif overall_score >= 0.6:
        return 1
    else:
        return 2

if __name__ == "__main__":
    exit(main())