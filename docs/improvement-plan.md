# 数字人RSS新闻系统 - 智能化改进方案

## 🎯 目标转换：从固定源播报系统 → 智能新闻创作系统

### 原始需求分析
用户希望实现：参考文本反推 → 新闻分类 → RSS源匹配 → 智能选题 → 相似内容创作

### 当前系统局限
- 手动指定RSS源，无智能匹配
- 参考文本仅作风格模板，未做内容分析
- 缺少新闻分类和相似度判断机制

## 🛠️ 核心改进方案

### 1. 新增参考文本分析模块

```python
class ReferenceTextAnalyzer:
    """参考文本分析器"""
    
    async def analyze_reference_text(self, reference_text: str) -> Dict:
        """
        分析参考文本，提取新闻类型、主题、关键词等
        
        Returns:
            {
                "news_category": "International|Defense|Technology|...",
                "main_topics": ["topic1", "topic2"],
                "keywords": ["keyword1", "keyword2"],
                "content_style": "breaking|formal|conversational|analysis",
                "geographic_focus": ["region1", "region2"],
                "sentiment": "positive|negative|neutral",
                "complexity_level": "basic|intermediate|advanced"
            }
        """
        prompt = f"""
        分析以下新闻文本，提取关键信息：
        
        文本内容：{reference_text}
        
        请返回JSON格式，包含：
        1. news_category: 新闻类别（从以下选择：International News, Defense, Technology, Science, Health & Medicine, US Politics, Business, Sports, Entertainment, Environment, Education, Space, Cybersecurity, Economics, Social Issues）
        2. main_topics: 3-5个主要话题
        3. keywords: 10-15个关键词
        4. content_style: 内容风格
        5. geographic_focus: 地理焦点区域
        6. sentiment: 情感倾向
        7. complexity_level: 复杂度等级
        """
        
        response = await self.llm_call(prompt)
        return json.loads(response.content)
```

### 2. 智能RSS源匹配引擎

```python
class SmartRSSMatcher:
    """智能RSS源匹配器"""
    
    def __init__(self):
        # 加载RSS源配置
        with open('config/rss.json', 'r') as f:
            self.rss_sources = json.load(f)
        
        # 构建类别-RSS源映射
        self.category_mapping = {
            "International": ["International News"],
            "Military": ["Defense"], 
            "Technology": ["Technology (General)", "AI/ML"],
            "Science": ["Science (General)"],
            "Health": ["Health & Medicine"],
            "Politics": ["US Politics"],
            "Business": ["Business & Finance"],
            "Environment": ["Environment"],
            # ... 更多映射
        }
    
    def match_rss_sources(self, analysis_result: Dict) -> List[Dict]:
        """
        基于分析结果匹配最相关的RSS源
        
        Args:
            analysis_result: 参考文本分析结果
            
        Returns:
            List[Dict]: 按相关性排序的RSS源列表
        """
        category = analysis_result["news_category"]
        topics = analysis_result["main_topics"]
        geo_focus = analysis_result.get("geographic_focus", [])
        
        # 1. 精确类别匹配
        primary_sources = []
        if category in self.category_mapping:
            for cat_name in self.category_mapping[category]:
                if cat_name in self.rss_sources:
                    primary_sources.extend(self.rss_sources[cat_name])
        
        # 2. 主题相似度匹配
        topic_sources = self._match_by_topics(topics)
        
        # 3. 地理区域匹配
        geo_sources = self._match_by_geography(geo_focus)
        
        # 4. 综合评分排序
        all_sources = self._calculate_relevance_score(
            primary_sources, topic_sources, geo_sources, analysis_result
        )
        
        return all_sources[:5]  # 返回top 5最相关的源
```

### 3. 增强的工作流程设计

```python
class EnhancedSmartWorkflow(QuotaAwareWorkflow):
    """智能新闻创作工作流"""
    
    def __init__(self, language: str = "English", retry_config: str = "default"):
        super().__init__(language, retry_config)
        self.text_analyzer = ReferenceTextAnalyzer()
        self.rss_matcher = SmartRSSMatcher()
        self.content_similarity = ContentSimilarityEngine()
    
    def create_smart_workflow(self):
        """创建智能化工作流图"""
        workflow = StateGraph(SmartWorkflowState)
        
        # 新的智能化节点
        workflow.add_node("analyze_reference", self.analyze_reference_text)
        workflow.add_node("match_rss_sources", self.match_relevant_sources)
        workflow.add_node("fetch_multi_rss", self.fetch_multiple_rss_sources)
        workflow.add_node("similarity_filter", self.filter_similar_content)
        workflow.add_node("intelligent_selection", self.select_best_news)
        workflow.add_node("adaptive_generation", self.generate_similar_content)
        
        # 工作流程
        workflow.set_entry_point("analyze_reference")
        workflow.add_edge("analyze_reference", "match_rss_sources")
        workflow.add_edge("match_rss_sources", "fetch_multi_rss")
        workflow.add_edge("fetch_multi_rss", "similarity_filter")
        workflow.add_edge("similarity_filter", "intelligent_selection")
        workflow.add_edge("intelligent_selection", "adaptive_generation")
        
        return workflow
```

### 4. 新的状态管理结构

```python
class SmartWorkflowState(BaseModel):
    """智能工作流状态"""
    # 输入
    reference_text: str
    target_language: str = "English"
    
    # 分析结果
    text_analysis: Optional[Dict] = None
    matched_sources: Optional[List[Dict]] = None
    
    # 内容获取
    multi_rss_data: Optional[Dict[str, List]] = None  # {source_name: [news_list]}
    filtered_content: Optional[List[Dict]] = None
    
    # 智能选择
    selected_news: Optional[List[Dict]] = None
    similarity_scores: Optional[List[float]] = None
    
    # 最终输出
    generated_content: Optional[Dict] = None
    metadata: Optional[Dict] = None
```

### 5. 内容相似度引擎

```python
class ContentSimilarityEngine:
    """内容相似度分析引擎"""
    
    async def calculate_similarity(self, reference_text: str, news_list: List[Dict]) -> List[Dict]:
        """
        计算参考文本与新闻列表的相似度
        
        Args:
            reference_text: 参考文本
            news_list: 新闻列表
            
        Returns:
            List[Dict]: 带相似度得分的新闻列表
        """
        scored_news = []
        
        for news in news_list:
            # 1. 语义相似度（使用LLM）
            semantic_score = await self._calculate_semantic_similarity(
                reference_text, news['content']
            )
            
            # 2. 关键词重叠度
            keyword_score = self._calculate_keyword_overlap(
                reference_text, news['title'] + ' ' + news['summary']
            )
            
            # 3. 主题一致性
            topic_score = await self._calculate_topic_consistency(
                reference_text, news
            )
            
            # 综合得分
            final_score = (semantic_score * 0.5 + 
                          keyword_score * 0.3 + 
                          topic_score * 0.2)
            
            scored_news.append({
                **news,
                'similarity_score': final_score,
                'semantic_score': semantic_score,
                'keyword_score': keyword_score,
                'topic_score': topic_score
            })
        
        return sorted(scored_news, key=lambda x: x['similarity_score'], reverse=True)
```

## 🔄 新的API接口设计

```python
class SmartDigitalHumanRequest(BaseModel):
    reference_text: LongText = Field(
        description="参考新闻文本，系统将分析其类型和特征，自动匹配相关RSS源并创作类似内容"
    )
    target_language: str = Field(default="English", description="目标语言")
    content_count: int = Field(default=3, description="生成新闻条数，默认3条")
    similarity_threshold: float = Field(default=0.6, description="相似度阈值，0-1之间")
    style_preference: str = Field(default="auto", description="风格偏好：auto/formal/conversational/breaking")

@router.post("/smart_create")
async def smart_create_news(req: SmartDigitalHumanRequest):
    """
    智能新闻创作接口
    基于参考文本自动分析、匹配RSS源、选题并创作相似内容
    """
    smart_workflow = EnhancedSmartWorkflow(
        language=req.target_language,
        retry_config="default"
    )
    
    initial_state = SmartWorkflowState(
        reference_text=req.reference_text,
        target_language=req.target_language
    )
    
    return StreamingResponse(
        smart_workflow.run_smart_workflow_async(initial_state),
        media_type="text/event-stream"
    )
```

## 📊 实现优先级

### Phase 1: 基础智能化 (2-3周)
1. ✅ 实现参考文本分析模块
2. ✅ 构建RSS源匹配引擎  
3. ✅ 修改工作流支持多源获取

### Phase 2: 相似度引擎 (2-3周)  
1. ✅ 实现内容相似度计算
2. ✅ 构建智能选题机制
3. ✅ 优化生成质量

### Phase 3: 系统优化 (1-2周)
1. ✅ 性能优化和缓存
2. ✅ 监控和日志完善
3. ✅ 用户体验改进

## 🎯 预期效果

### 用户体验提升
- **输入简化**：只需提供参考文本，无需手动选择RSS源
- **智能匹配**：自动分析文本特征，匹配最相关的新闻源
- **内容质量**：基于相似度算法，确保生成内容与参考文本风格一致

### 技术能力增强
- **自适应性**：能够处理各种类型的新闻文本
- **扩展性**：易于添加新的RSS源和新闻类别
- **准确性**：通过多维度相似度计算提高内容匹配精度

这个改进方案将把现有的"固定源播报系统"升级为真正的"智能新闻创作系统"，完全符合您的原始需求目标。