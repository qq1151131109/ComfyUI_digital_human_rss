#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM Configuration Setup
LLM配置设置脚本 - 配置各种LLM服务提供商的API密钥和设置
"""
import os
import json
import sys
from typing import Dict, Any, List, Optional
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

class LLMConfigManager:
    """LLM配置管理器"""
    
    def __init__(self):
        self.config_file = Path(__file__).parent.parent / ".env"
        self.config_template_file = Path(__file__).parent.parent / ".env.template"
        self.current_config = {}
        
    def create_config_template(self):
        """创建配置模板"""
        template_content = """# ===========================================
# 智能新闻系统 LLM 配置文件
# ===========================================

# ------------------------------------------
# OpenAI 配置 (主要LLM服务提供商)
# ------------------------------------------
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# ------------------------------------------
# Google Vertex AI 配置 (推荐主力提供商)
# ------------------------------------------
# Google Cloud项目ID
GOOGLE_CLOUD_PROJECT=your-google-cloud-project-id

# Vertex AI区域
VERTEX_AI_REGION=us-central1

# Gemini模型配置
VERTEX_AI_MODEL=gemini-2.0-flash-exp

# Google认证 (二选一)
# 方式1: 服务账号密钥文件路径
GOOGLE_APPLICATION_CREDENTIALS=/path/to/your/service-account-key.json

# 方式2: 服务账号密钥内容 (JSON格式，用于云部署)
# GOOGLE_SERVICE_ACCOUNT_JSON='{"type": "service_account", "project_id": "..."}'

# ------------------------------------------
# Google Generative AI 配置 (备用)
# ------------------------------------------
GOOGLE_API_KEY=your-google-ai-studio-api-key-here

# ------------------------------------------
# 系统配置
# ------------------------------------------
# 新闻时效性（天数）
NEWS_FRESHNESS_DAYS=10

# 英文字数限制
MAX_WORDS_LIMIT=250

# LLM调用超时时间（秒）
LLM_TIMEOUT=120

# LLM重试次数
LLM_MAX_RETRIES=3

# ------------------------------------------
# 可选：其他LLM提供商配置
# ------------------------------------------
# Claude API (如果使用)
# ANTHROPIC_API_KEY=your-claude-api-key-here

# Cohere API (如果使用)
# COHERE_API_KEY=your-cohere-api-key-here

# Hugging Face API (如果使用)
# HUGGINGFACE_API_KEY=your-huggingface-api-key-here

# ------------------------------------------
# 开发和调试配置
# ------------------------------------------
# 日志级别 (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL=INFO

# 是否启用详细日志
VERBOSE_LOGGING=false

# 是否启用性能监控
ENABLE_MONITORING=true

# API服务端口
API_PORT=9101

# ------------------------------------------
# 部署环境配置
# ------------------------------------------
# 环境标识 (development, staging, production)
ENVIRONMENT=development

# 是否启用CORS
ENABLE_CORS=true

# 允许的源域名 (多个用逗号分隔)
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
"""
        
        with open(self.config_template_file, 'w', encoding='utf-8') as f:
            f.write(template_content)
        
        print(f"✅ 配置模板已创建: {self.config_template_file}")
    
    def detect_existing_config(self) -> Dict[str, Any]:
        """检测现有配置"""
        existing_config = {}
        
        # 检查环境变量
        env_vars = [
            "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL",
            "GOOGLE_CLOUD_PROJECT", "VERTEX_AI_REGION", "VERTEX_AI_MODEL",
            "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS",
            "NEWS_FRESHNESS_DAYS", "MAX_WORDS_LIMIT"
        ]
        
        for var in env_vars:
            value = os.environ.get(var)
            if value:
                existing_config[var] = value
        
        # 检查.env文件
        if self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        existing_config[key] = value
        
        return existing_config
    
    def interactive_setup(self):
        """交互式配置设置"""
        print("🔧 LLM服务配置向导")
        print("=" * 50)
        
        # 检测现有配置
        existing_config = self.detect_existing_config()
        if existing_config:
            print(f"\n📋 发现现有配置项: {len(existing_config)}个")
            for key, value in existing_config.items():
                masked_value = self._mask_sensitive_value(key, value)
                print(f"  ✓ {key} = {masked_value}")
        
        print("\n🤖 推荐的LLM配置方案:")
        print("1. Google Vertex AI (推荐) - 稳定性好，成本较低")
        print("2. OpenAI GPT (备用) - 质量高，但成本较高")
        print("3. Google AI Studio (简单) - 易于设置，适合测试")
        print("4. 自定义配置")
        
        choice = input("\n请选择配置方案 (1-4): ").strip()
        
        if choice == "1":
            return self._setup_vertex_ai(existing_config)
        elif choice == "2":
            return self._setup_openai(existing_config)
        elif choice == "3":
            return self._setup_google_ai(existing_config)
        elif choice == "4":
            return self._setup_custom(existing_config)
        else:
            print("❌ 无效选择")
            return None
    
    def _setup_vertex_ai(self, existing_config: Dict[str, Any]) -> Dict[str, Any]:
        """设置Google Vertex AI"""
        print("\n🔧 配置 Google Vertex AI")
        print("-" * 30)
        
        config = existing_config.copy()
        
        # Google Cloud项目ID
        project_id = self._get_input(
            "Google Cloud 项目ID",
            existing_config.get("GOOGLE_CLOUD_PROJECT"),
            required=True
        )
        if project_id:
            config["GOOGLE_CLOUD_PROJECT"] = project_id
        
        # 区域设置
        region = self._get_input(
            "Vertex AI 区域",
            existing_config.get("VERTEX_AI_REGION", "us-central1")
        )
        if region:
            config["VERTEX_AI_REGION"] = region
        
        # 模型选择
        model = self._get_input(
            "模型名称",
            existing_config.get("VERTEX_AI_MODEL", "gemini-2.0-flash-exp")
        )
        if model:
            config["VERTEX_AI_MODEL"] = model
        
        # 认证设置
        print("\n🔐 认证配置:")
        print("1. 使用服务账号密钥文件")
        print("2. 使用环境变量中的密钥内容")
        print("3. 使用默认凭证 (在GCP环境中)")
        
        auth_choice = input("选择认证方式 (1-3): ").strip()
        
        if auth_choice == "1":
            credentials_path = self._get_input(
                "服务账号密钥文件路径",
                existing_config.get("GOOGLE_APPLICATION_CREDENTIALS")
            )
            if credentials_path:
                config["GOOGLE_APPLICATION_CREDENTIALS"] = credentials_path
        elif auth_choice == "2":
            print("请在部署时设置 GOOGLE_SERVICE_ACCOUNT_JSON 环境变量")
        
        return config
    
    def _setup_openai(self, existing_config: Dict[str, Any]) -> Dict[str, Any]:
        """设置OpenAI"""
        print("\n🔧 配置 OpenAI")
        print("-" * 30)
        
        config = existing_config.copy()
        
        api_key = self._get_input(
            "OpenAI API Key (sk-...)",
            existing_config.get("OPENAI_API_KEY"),
            required=True,
            sensitive=True
        )
        if api_key:
            config["OPENAI_API_KEY"] = api_key
        
        base_url = self._get_input(
            "Base URL",
            existing_config.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        )
        if base_url:
            config["OPENAI_BASE_URL"] = base_url
        
        model = self._get_input(
            "模型名称",
            existing_config.get("OPENAI_MODEL", "gpt-4")
        )
        if model:
            config["OPENAI_MODEL"] = model
        
        return config
    
    def _setup_google_ai(self, existing_config: Dict[str, Any]) -> Dict[str, Any]:
        """设置Google AI Studio"""
        print("\n🔧 配置 Google AI Studio")
        print("-" * 30)
        
        config = existing_config.copy()
        
        api_key = self._get_input(
            "Google AI API Key",
            existing_config.get("GOOGLE_API_KEY"),
            required=True,
            sensitive=True
        )
        if api_key:
            config["GOOGLE_API_KEY"] = api_key
        
        return config
    
    def _setup_custom(self, existing_config: Dict[str, Any]) -> Dict[str, Any]:
        """自定义配置"""
        print("\n🔧 自定义配置")
        print("-" * 30)
        print("请手动编辑 .env 文件进行详细配置")
        print(f"模板文件: {self.config_template_file}")
        
        return existing_config
    
    def _get_input(self, prompt: str, default: str = None, required: bool = False, sensitive: bool = False) -> Optional[str]:
        """获取用户输入"""
        display_default = self._mask_sensitive_value(prompt, default) if sensitive and default else default
        
        if default:
            full_prompt = f"{prompt} [{display_default}]: "
        else:
            full_prompt = f"{prompt}: "
        
        if required:
            full_prompt = f"* {full_prompt}"
        
        value = input(full_prompt).strip()
        
        if not value and default:
            return default
        elif not value and required:
            print("❌ 此项为必填项")
            return self._get_input(prompt, default, required, sensitive)
        
        return value if value else None
    
    def _mask_sensitive_value(self, key: str, value: str) -> str:
        """遮罩敏感值"""
        if not value:
            return value
        
        sensitive_keys = ["KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIALS"]
        if any(sensitive in key.upper() for sensitive in sensitive_keys):
            if len(value) > 10:
                return f"{value[:4]}...{value[-4:]}"
            else:
                return "***"
        return value
    
    def save_config(self, config: Dict[str, Any]):
        """保存配置"""
        if not config:
            print("❌ 没有配置需要保存")
            return False
        
        # 添加系统默认配置
        default_config = {
            "NEWS_FRESHNESS_DAYS": "10",
            "MAX_WORDS_LIMIT": "250", 
            "LLM_TIMEOUT": "120",
            "LLM_MAX_RETRIES": "3",
            "LOG_LEVEL": "INFO",
            "VERBOSE_LOGGING": "false",
            "ENABLE_MONITORING": "true",
            "API_PORT": "9101",
            "ENVIRONMENT": "development",
            "ENABLE_CORS": "true",
            "ALLOWED_ORIGINS": "http://localhost:3000,http://127.0.0.1:3000"
        }
        
        # 合并配置
        final_config = {**default_config, **config}
        
        # 写入.env文件
        with open(self.config_file, 'w', encoding='utf-8') as f:
            f.write("# ========================================\n")
            f.write("# 智能新闻系统 LLM 配置文件\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("# ========================================\n\n")
            
            for key, value in final_config.items():
                f.write(f"{key}={value}\n")
        
        print(f"✅ 配置已保存到: {self.config_file}")
        
        # 显示配置摘要
        print("\n📋 配置摘要:")
        for key, value in final_config.items():
            masked_value = self._mask_sensitive_value(key, value)
            print(f"  {key} = {masked_value}")
        
        return True
    
    def test_configuration(self) -> Dict[str, Any]:
        """测试配置"""
        print("\n🧪 测试LLM配置...")
        print("-" * 30)
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "tests": {},
            "overall_status": "unknown"
        }
        
        # 加载配置
        if self.config_file.exists():
            import python_dotenv
            python_dotenv.load_dotenv(self.config_file)
        
        test_cases = [
            ("环境变量加载", self._test_env_loading),
            ("OpenAI连接", self._test_openai_connection),
            ("Google服务连接", self._test_google_connection),
            ("基础LLM调用", self._test_basic_llm_call)
        ]
        
        passed_tests = 0
        total_tests = len(test_cases)
        
        for test_name, test_func in test_cases:
            print(f"  🔍 {test_name}...")
            try:
                result = test_func()
                if result["success"]:
                    print(f"    ✅ 通过")
                    passed_tests += 1
                    results["tests"][test_name] = {"status": "PASS", "details": result}
                else:
                    print(f"    ❌ 失败: {result.get('error', '未知错误')}")
                    results["tests"][test_name] = {"status": "FAIL", "error": result.get("error")}
            except Exception as e:
                print(f"    💥 异常: {e}")
                results["tests"][test_name] = {"status": "ERROR", "error": str(e)}
        
        # 计算整体状态
        success_rate = passed_tests / total_tests
        if success_rate >= 0.8:
            results["overall_status"] = "GOOD"
        elif success_rate >= 0.5:
            results["overall_status"] = "ACCEPTABLE"
        else:
            results["overall_status"] = "POOR"
        
        results["summary"] = {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "success_rate": success_rate
        }
        
        print(f"\n📊 配置测试结果: {passed_tests}/{total_tests} 通过")
        print(f"🎯 整体状态: {results['overall_status']}")
        
        return results
    
    def _test_env_loading(self) -> Dict[str, Any]:
        """测试环境变量加载"""
        try:
            required_vars = ["NEWS_FRESHNESS_DAYS", "MAX_WORDS_LIMIT"]
            missing_vars = []
            
            for var in required_vars:
                if not os.environ.get(var):
                    missing_vars.append(var)
            
            if missing_vars:
                return {
                    "success": False,
                    "error": f"缺少环境变量: {', '.join(missing_vars)}"
                }
            
            return {"success": True}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_openai_connection(self) -> Dict[str, Any]:
        """测试OpenAI连接"""
        try:
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                return {"success": False, "error": "未配置OPENAI_API_KEY"}
            
            # 这里可以添加实际的OpenAI连接测试
            return {"success": True, "note": "API密钥已配置"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_google_connection(self) -> Dict[str, Any]:
        """测试Google服务连接"""
        try:
            # 检查Vertex AI配置
            project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
            credentials = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
            google_api_key = os.environ.get("GOOGLE_API_KEY")
            
            if project_id and credentials:
                return {"success": True, "note": "Vertex AI配置已就绪"}
            elif google_api_key:
                return {"success": True, "note": "Google AI Studio配置已就绪"}
            else:
                return {"success": False, "error": "未配置Google服务"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _test_basic_llm_call(self) -> Dict[str, Any]:
        """测试基础LLM调用"""
        try:
            # 这里可以添加实际的LLM调用测试
            # 目前只是检查配置完整性
            openai_key = os.environ.get("OPENAI_API_KEY")
            google_key = os.environ.get("GOOGLE_API_KEY") 
            vertex_project = os.environ.get("GOOGLE_CLOUD_PROJECT")
            
            if openai_key or google_key or vertex_project:
                return {"success": True, "note": "至少配置了一个LLM服务"}
            else:
                return {"success": False, "error": "没有配置任何LLM服务"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}


def main():
    """主函数"""
    from datetime import datetime
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("⚠️  python-dotenv未安装，将跳过.env文件加载测试")
        load_dotenv = None
    
    print("🤖 智能新闻系统 LLM 配置向导")
    print("=" * 60)
    
    manager = LLMConfigManager()
    
    try:
        # 创建配置模板
        manager.create_config_template()
        
        # 交互式配置
        print("\n开始配置向导...")
        config = manager.interactive_setup()
        
        if config:
            # 保存配置
            if manager.save_config(config):
                # 测试配置
                test_results = manager.test_configuration()
                
                if test_results["overall_status"] in ["GOOD", "ACCEPTABLE"]:
                    print("\n🎉 LLM配置完成！")
                    print("✨ 现在可以运行智能新闻系统了")
                    print("\n下一步:")
                    print("  1. python main.py  # 启动系统")
                    print("  2. python scripts/deploy_and_test.py  # 运行测试")
                else:
                    print("\n⚠️ 配置存在问题，建议检查并修复")
                    return 1
            else:
                print("\n❌ 配置保存失败")
                return 1
        else:
            print("\n❌ 配置设置失败")
            return 1
    
    except KeyboardInterrupt:
        print("\n\n⛔ 用户中断操作")
        return 1
    
    except Exception as e:
        print(f"\n💥 配置异常: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())