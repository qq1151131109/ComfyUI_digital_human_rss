# LLM驱动的智能选题与文案创作方案

## 🎯 核心思路

基于现有的RSS分类和LLM驱动架构，重点优化两个核心环节：
1. **参考文案分析 → RSS源智能匹配**
2. **LLM驱动的深度选题与文案创作**

## 📋 当前系统优势分析

### ✅ 已具备的能力
- **完整RSS分类体系**: 15个分类、175个高质量源
- **成熟的LLM调用架构**: QuotaAwareWorkflow + 多Provider容错
- **智能选题机制**: prompt_template.py 中已有价值评估逻辑
- **参考脚本匹配**: 能分析参考文案结构并复制风格

### 🔧 需要增强的部分
1. **参考文案 → RSS分类的自动匹配**
2. **跨多个RSS源的内容聚合与筛选**
3. **更深度的主题相似性分析**

## 🚀 实用改进方案

### 1. 增加参考文案分析节点

```python
class ReferenceAnalysisPrompt:
    """参考文案分析Prompt"""
    
    @staticmethod
    def get_reference_analysis_prompt(reference_text: str) -> str:
        return f'''
        分析以下参考新闻文案，提取关键特征信息：

        参考文案：
        {reference_text}

        请返回JSON格式分析结果：
        {{
            "news_categories": ["从以下选择2-3个最相关的: International News, Defense, Technology, Science, Health & Medicine, US Politics, Business, Sports, Entertainment, Environment, Education, Space, Cybersecurity, Economics, Social Issues"],
            "main_topics": ["主要话题关键词"],
            "content_style": "新闻风格: breaking/formal/analysis/feature",
            "geographic_focus": ["地理重点区域"],
            "time_sensitivity": "时效性: breaking/recent/evergreen",
            "audience_level": "受众层次: general/expert/academic",
            "key_entities": ["关键人物、机构、地点"],
            "story_angle": "报道角度: political/economic/social/technical/human_interest"
        }}
        
        分析要求：
        1. 准确识别新闻类别，优先选择最匹配的2-3个分类
        2. 提取核心主题词，便于后续内容匹配
        3. 识别内容特征，指导RSS源选择和文案创作风格
        '''
```

### 2. 智能RSS源选择策略

```python
class SmartRSSSelector:
    """智能RSS源选择器"""
    
    def __init__(self):
        with open('config/rss.json', 'r') as f:
            self.rss_config = json.load(f)
    
    def select_relevant_sources(self, analysis_result: Dict) -> List[Dict]:
        """
        基于参考文案分析结果选择相关RSS源
        
        策略：
        1. 优先选择直接匹配的分类
        2. 考虑地理重点选择区域性源
        3. 根据时效性选择快讯型或深度型源
        """
        selected_sources = []
        categories = analysis_result.get("news_categories", [])
        geo_focus = analysis_result.get("geographic_focus", [])
        time_sensitivity = analysis_result.get("time_sensitivity", "recent")
        
        # 1. 主分类匹配
        for category in categories:
            if category in self.rss_config:
                # 每个分类选择2-3个高质量源
                sources = self.rss_config[category][:3]
                selected_sources.extend(sources)
        
        # 2. 地理区域优化
        if "Asia" in geo_focus or "China" in geo_focus:
            selected_sources.extend([
                {"name": "South China Morning Post", "link": "https://www.scmp.com/rss/91/feed"},
                {"name": "Channel NewsAsia", "link": "https://www.channelnewsasia.com/rssfeeds/8395986"}
            ])
        
        if "Europe" in geo_focus:
            selected_sources.extend([
                {"name": "Euronews", "link": "https://www.euronews.com/rss"},
                {"name": "POLITICO Europe", "link": "https://www.politico.eu/feed/"}
            ])
        
        # 3. 时效性优化
        if time_sensitivity == "breaking":
            # 优先选择快讯型源
            selected_sources.insert(0, {
                "name": "BBC Breaking News", 
                "link": "http://feeds.bbci.co.uk/news/rss.xml"
            })
        
        # 去重并限制数量
        unique_sources = []
        seen_names = set()
        for source in selected_sources:
            if source["name"] not in seen_names:
                unique_sources.append(source)
                seen_names.add(source["name"])
                if len(unique_sources) >= 5:  # 最多5个源
                    break
        
        return unique_sources
```

### 3. 增强的多源内容聚合节点

```python
def fetch_multi_source_news(self, state: WorkflowState) -> WorkflowState:
    """
    获取多个RSS源的新闻内容并进行初步筛选
    """
    try:
        if not state.selected_rss_sources:
            state.error = "No RSS sources selected"
            return state
        
        all_news = []
        for source in state.selected_rss_sources:
            try:
                # 获取单个源的新闻
                source_state = WorkflowState(
                    rss_url=source["link"],
                    source_name=source["name"]
                )
                source_state = self.fetch_rss_data(source_state)
                source_state = self.parse_news_content(source_state)
                source_state = self.check_news_freshness(source_state)
                
                if source_state.news_list:
                    # 为每条新闻添加来源标记
                    for news in source_state.news_list:
                        news['source'] = source["name"]
                        news['source_category'] = source.get("category", "")
                    all_news.extend(source_state.news_list)
                    
            except Exception as e:
                logger.warning(f"Failed to fetch from {source['name']}: {e}")
                continue
        
        state.aggregated_news = all_news
        state.total_news_count = len(all_news)
        logger.info(f"Aggregated {len(all_news)} news from {len(state.selected_rss_sources)} sources")
        
        return state
    except Exception as e:
        state.error = f"Multi-source news aggregation failed: {e}"
        return state
```

### 4. LLM驱动的深度选题机制

```python
class IntelligentTopicSelector:
    """智能选题器"""
    
    def get_topic_selection_prompt(self, reference_analysis: Dict, all_news: List[Dict]) -> str:
        """
        生成深度选题分析的Prompt
        """
        return f'''
        基于参考文案分析和聚合新闻内容，进行智能选题：

        【参考文案特征】
        - 新闻类别: {reference_analysis.get("news_categories")}
        - 主要话题: {reference_analysis.get("main_topics")}
        - 报道角度: {reference_analysis.get("story_angle")}
        - 内容风格: {reference_analysis.get("content_style")}
        - 关键实体: {reference_analysis.get("key_entities")}

        【候选新闻内容】
        {json.dumps(all_news[:20], ensure_ascii=False, indent=2)}

        请进行深度分析选题，返回JSON格式：
        {{
            "selected_news": [
                {{
                    "news_index": 0,  // 在候选列表中的索引
                    "relevance_score": 0.95,  // 与参考文案的相关度 0-1
                    "topic_similarity": 0.90,  // 话题相似度
                    "angle_match": 0.85,  // 报道角度匹配度
                    "selection_reason": "选择理由：具体说明为什么这条新闻与参考文案相关",
                    "content_potential": "内容潜力：评估这条新闻的报道价值和展开空间"
                }}
            ],
            "selection_strategy": "选题策略说明",
            "content_focus": "内容重点方向"
        }}

        选题要求：
        1. 严格基于参考文案的主题和角度进行匹配
        2. 优先选择话题相似度高、有深度展开空间的新闻
        3. 考虑新闻的时效性和影响力
        4. 选择2-4条最佳新闻，确保质量优于数量
        5. 为每条选择提供详细的理由分析
        '''

    async def intelligent_topic_selection(self, state: WorkflowState) -> WorkflowState:
        """
        执行智能选题分析
        """
        try:
            if not state.reference_analysis or not state.aggregated_news:
                state.error = "Missing reference analysis or aggregated news"
                return state

            # 调用LLM进行深度选题分析
            selection_prompt = self.get_topic_selection_prompt(
                state.reference_analysis, 
                state.aggregated_news
            )
            
            response = self.safe_llm_call(
                [HumanMessage(content=selection_prompt)],
                "Intelligent topic selection"
            )
            
            if response is None:
                state.error = "Topic selection LLM call failed"
                return state
            
            selection_result = safe_json_parse(str(response.content))
            
            # 提取选中的新闻
            selected_news = []
            for item in selection_result.get("selected_news", []):
                news_index = item.get("news_index")
                if 0 <= news_index < len(state.aggregated_news):
                    news = state.aggregated_news[news_index].copy()
                    news['selection_score'] = item.get("relevance_score", 0)
                    news['selection_reason'] = item.get("selection_reason", "")
                    news['content_potential'] = item.get("content_potential", "")
                    selected_news.append(news)
            
            state.selected_news = selected_news
            state.selection_metadata = {
                "strategy": selection_result.get("selection_strategy", ""),
                "content_focus": selection_result.get("content_focus", ""),
                "total_candidates": len(state.aggregated_news),
                "selected_count": len(selected_news)
            }
            
            logger.info(f"Intelligent selection: {len(selected_news)} news from {len(state.aggregated_news)} candidates")
            return state
            
        except Exception as e:
            state.error = f"Intelligent topic selection failed: {e}"
            return state
```

### 5. 增强的文案创作Prompt

```python
def get_enhanced_content_creation_prompt(reference_text: str, reference_analysis: Dict, selected_news: List[Dict], selection_metadata: Dict) -> str:
    """
    增强版内容创作Prompt，整合参考分析和选题结果
    """
    return f'''
    基于参考文案深度分析和智能选题结果，创作高质量新闻内容：

    【参考文案原文】
    {reference_text}

    【参考文案特征分析】
    - 内容风格: {reference_analysis.get("content_style")}
    - 报道角度: {reference_analysis.get("story_angle")}
    - 受众层次: {reference_analysis.get("audience_level")}
    - 关键特征: {reference_analysis.get("main_topics")}

    【精选新闻素材】
    {json.dumps(selected_news, ensure_ascii=False, indent=2)}

    【选题策略】
    {selection_metadata.get("strategy", "")}
    
    【内容重点】
    {selection_metadata.get("content_focus", "")}

    创作要求：
    1. **深度模仿参考文案的写作风格**：
       - 句式结构、段落节奏、表达习惯
       - 专业术语使用、信息密度控制
       - 叙述角度、观点表达方式

    2. **智能内容整合**：
       - 将选中的新闻按逻辑关系重新组织
       - 突出新闻间的内在联系和趋势
       - 保持信息的准确性和完整性

    3. **价值提升**：
       - 提供背景分析和深度解读
       - 加入专业观点和影响评估
       - 确保内容的新闻价值和可读性

    4. **格式要求**：
       返回JSON格式，包含以下字段：
       {{
           "broadcast_title": "新闻标题",
           "full_broadcast_text": "完整文案内容",
           "broadcast_duration": "预估时长",
           "tone_style": "内容风格",
           "target_audience": "目标受众",
           "generated_at": "生成时间",
           "metadata": {{
               "reference_similarity": "与参考文案的相似度评估",
               "news_sources": ["使用的新闻源列表"],
               "key_innovations": "内容创新点",
               "quality_score": "内容质量自评分"
           }}
       }}

    请确保生成的内容既保持了参考文案的精髓，又融合了最新的新闻信息，实现智能化的内容创作。
    '''
```

## 🔄 优化后的工作流程

```python
def create_enhanced_workflow(self):
    """创建增强版工作流"""
    workflow = StateGraph(EnhancedWorkflowState)
    
    # 新增节点
    workflow.add_node("analyze_reference", self.analyze_reference_text)
    workflow.add_node("select_rss_sources", self.select_relevant_rss_sources)
    workflow.add_node("aggregate_news", self.fetch_multi_source_news)
    workflow.add_node("intelligent_selection", self.intelligent_topic_selection)
    workflow.add_node("enhanced_creation", self.enhanced_content_creation)
    
    # 保留现有节点
    workflow.add_node("translate_script", self.translate_script)
    workflow.add_node("polish_script", self.polish_broadcast_text)
    workflow.add_node("detect_language", self.detect_language)
    workflow.add_node("format_output", self.format_final_output)
    
    # 流程连接
    workflow.set_entry_point("analyze_reference")
    workflow.add_edge("analyze_reference", "select_rss_sources")
    workflow.add_edge("select_rss_sources", "aggregate_news")
    workflow.add_edge("aggregate_news", "intelligent_selection")
    workflow.add_edge("intelligent_selection", "enhanced_creation")
    workflow.add_edge("enhanced_creation", "translate_script")
    # ... 后续节点保持不变
    
    return workflow
```

## 📊 新的API设计

```python
class EnhancedDigitalHumanRequest(BaseModel):
    reference_text: str = Field(description="参考新闻文案，系统将分析其特征并创作相似内容")
    target_language: str = Field(default="English", description="目标语言")
    max_news_count: int = Field(default=4, description="最大选题数量")
    similarity_threshold: float = Field(default=0.7, description="相似度阈值")
    content_depth: str = Field(default="standard", description="内容深度: brief/standard/detailed")

@router.post("/enhanced_create")
async def enhanced_create_content(req: EnhancedDigitalHumanRequest):
    """
    增强版智能内容创作
    基于参考文案进行深度分析、智能选题和高质量文案创作
    """
    pass
```

## 🎯 实施优势

### 1. **基于现有架构** 
- 充分利用现有的RSS分类和LLM架构
- 无需大幅重构，风险可控

### 2. **LLM驱动的核心优势**
- **深度理解**: LLM分析参考文案的深层特征
- **智能匹配**: 基于语义相似性进行精准选题
- **风格复制**: 准确模仿参考文案的写作风格
- **内容创新**: 在保持风格的基础上融入新信息

### 3. **实际效果预期**
- 用户只需输入参考文案，系统自动完成从分析到创作的全流程
- 生成内容在风格上高度相似，在信息上保持最新
- 支持跨多个RSS源的内容聚合，提高选题质量

这个方案在现有架构基础上，通过LLM的深度分析和智能决策能力，实现了真正的"参考文案驱动的智能新闻创作"。