#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ComfyUI Digital Human RSS 节点基础测试
验证所有节点能正常导入和基本功能
"""

def test_import():
    """测试所有节点能否正常导入"""
    print("🧪 测试节点导入...")
    
    try:
        import __init__
        nodes = __init__.NODE_CLASS_MAPPINGS
        
        print(f"✅ 成功注册 {len(nodes)} 个节点:")
        for name in nodes.keys():
            print(f"   - {name}")
        
        return True
    except Exception as e:
        print(f"❌ 节点导入失败: {e}")
        return False


def test_rss_source_selector():
    """测试RSS源选择节点"""
    print("\n🧪 测试 RSS Source Selector...")
    
    try:
        from nodes.rss_source_selector import RSSSourceSelector
        node = RSSSourceSelector()
        
        # 测试按分类选择
        result = node.process(
            selection_mode="category",
            category="International News"
        )
        
        rss_source = result[0]
        
        if rss_source.get("success"):
            print(f"✅ RSS源选择成功: {rss_source['source_name']}")
            return rss_source
        else:
            print(f"❌ RSS源选择失败: {rss_source.get('error', 'Unknown error')}")
            return None
            
    except Exception as e:
        print(f"❌ RSS源选择器测试异常: {e}")
        return None


def test_reference_script_loader():
    """测试参考脚本加载节点"""
    print("\n🧪 测试 Reference Script Loader...")
    
    try:
        from nodes.reference_script_loader import ReferenceScriptLoader
        node = ReferenceScriptLoader()
        
        result = node.process(
            script_style="default",
            load_from_file=True
        )
        
        reference_script = result[0]
        
        if reference_script.get("success"):
            print(f"✅ 参考脚本加载成功: {reference_script['style']} 风格")
            print(f"   来源: {reference_script['source']}")
            print(f"   字数: {reference_script['word_count']}")
            return reference_script
        else:
            print(f"❌ 参考脚本加载失败: {reference_script.get('error', 'Unknown error')}")
            return None
            
    except Exception as e:
        print(f"❌ 参考脚本加载器测试异常: {e}")
        return None


def main():
    """主测试函数"""
    print("🚀 ComfyUI Digital Human RSS 节点基础测试\n")
    print("=" * 60)
    
    # 测试导入
    if not test_import():
        return
    
    # 测试核心节点
    rss_source = test_rss_source_selector()
    reference_script = test_reference_script_loader()
    
    print("\n" + "=" * 60)
    if rss_source and reference_script:
        print("🎉 基础测试全部通过！")
        print("\n💡 提示：")
        print("- 要进行完整的工作流测试，请确保设置了LLM API密钥")
        print("- 在ComfyUI中使用这些节点构建工作流")
    else:
        print("⚠️  部分测试失败，请检查配置")
    
    print("🏁 测试完成")


if __name__ == "__main__":
    main()