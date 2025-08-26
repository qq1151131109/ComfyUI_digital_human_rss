# 基于话题聚类的智能选题方案

## 🎯 核心思路修正

### 正确的流程
```
RSS全面解析 → 话题聚类分析 → 参考内容匹配 → 智能选题创作
```

### 为什么这样设计更合理
1. **数据驱动**: 先获取全量数据，再进行分析
2. **话题发现**: 通过聚类发现当前热点话题趋势
3. **精准匹配**: 基于话题相似度而非简单的分类匹配
4. **动态选择**: 能发现跨分类的相关话题

## 🛠️ 技术实现方案

### 1. 全量RSS解析模块

```python
class ComprehensiveRSSParser:
    """全量RSS解析器"""
    
    def __init__(self):
        with open('config/rss.json', 'r') as f:
            self.rss_config = json.load(f)
    
    async def parse_all_rss_sources(self, max_news_per_source: int = 10) -> List[Dict]:
        """
        解析所有RSS源，获取全量新闻数据
        
        Args:
            max_news_per_source: 每个源最大新闻数量
            
        Returns:
            List[Dict]: 全量新闻列表，每条新闻包含完整元信息
        """
        all_news = []
        
        for category, sources in self.rss_config.items():
            logger.info(f"Processing category: {category}")
            
            for source in sources:
                try:
                    # 解析单个RSS源
                    source_news = await self._parse_single_source(
                        source, category, max_news_per_source
                    )
                    all_news.extend(source_news)
                    
                    # 避免过快请求
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse {source['name']}: {e}")
                    continue
        
        logger.info(f"Total parsed news: {len(all_news)}")
        return all_news
    
    async def _parse_single_source(self, source: Dict, category: str, max_count: int) -> List[Dict]:
        """解析单个RSS源"""
        try:
            # 获取RSS内容
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            request = urllib.request.Request(source["link"], headers=headers)
            
            with urllib.request.urlopen(request, timeout=30) as response:
                content = response.read().decode('utf-8')
            
            # 解析RSS
            feed = feedparser.parse(content)
            news_list = []
            
            for entry in feed.entries[:max_count]:
                # 提取新闻内容
                content_value = ""
                if entry.get("content"):
                    content_list = entry.get("content")
                    if content_list and len(content_list) > 0:
                        content_value = content_list[0].get("value", "")
                
                # 构建新闻对象
                news = {
                    "title": clean_text_content(str(entry.get("title", ""))),
                    "summary": clean_text_content(str(entry.get("summary", ""))),
                    "content": clean_text_content(str(content_value)),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "source_name": source["name"],
                    "source_category": category,
                    "source_link": source["link"],
                    # 添加用于聚类的完整文本
                    "full_text": f"{entry.get('title', '')} {entry.get('summary', '')} {content_value}"
                }
                
                # 过滤掉内容太少的新闻
                if len(news["full_text"].strip()) > 100:
                    news_list.append(news)
            
            return news_list
            
        except Exception as e:
            logger.error(f"Error parsing {source['name']}: {e}")
            return []
```

### 2. LLM驱动的话题聚类引擎

```python
class TopicClusteringEngine:
    """话题聚类引擎"""
    
    def __init__(self, llm_instance):
        self.llm = llm_instance
    
    async def perform_topic_clustering(self, all_news: List[Dict]) -> Dict[str, List[Dict]]:
        """
        对全量新闻进行话题聚类
        
        Args:
            all_news: 全量新闻列表
            
        Returns:
            Dict[str, List[Dict]]: 话题集群字典 {topic_name: [news_list]}
        """
        # Step 1: LLM提取每条新闻的核心话题
        news_with_topics = await self._extract_news_topics(all_news)
        
        # Step 2: LLM分析话题相似性，进行聚类
        topic_clusters = await self._cluster_by_topic_similarity(news_with_topics)
        
        # Step 3: 为每个集群生成描述性名称
        named_clusters = await self._generate_cluster_names(topic_clusters)
        
        return named_clusters
    
    async def _extract_news_topics(self, all_news: List[Dict]) -> List[Dict]:
        """为每条新闻提取核心话题"""
        batch_size = 20  # 批量处理以提高效率
        news_with_topics = []
        
        for i in range(0, len(all_news), batch_size):
            batch = all_news[i:i+batch_size]
            
            # 构建批量话题提取prompt
            prompt = self._build_topic_extraction_prompt(batch)
            
            response = await self._safe_llm_call(prompt, "Topic extraction")
            if response:
                try:
                    topics_result = json.loads(response.content)
                    
                    # 将话题信息添加到新闻中
                    for j, news in enumerate(batch):
                        if j < len(topics_result.get("topics", [])):
                            news["extracted_topic"] = topics_result["topics"][j]
                            news_with_topics.append(news)
                        
                except Exception as e:
                    logger.error(f"Topic extraction parsing error: {e}")
                    # 如果解析失败，仍添加新闻但没有话题信息
                    for news in batch:
                        news["extracted_topic"] = {"main_topic": "unknown", "keywords": []}
                        news_with_topics.append(news)
        
        return news_with_topics
    
    def _build_topic_extraction_prompt(self, news_batch: List[Dict]) -> str:
        """构建话题提取prompt"""
        news_texts = []
        for i, news in enumerate(news_batch):
            news_texts.append(f"[{i}] {news['title'][:100]}... | {news['summary'][:200]}...")
        
        return f'''
        分析以下新闻内容，为每条新闻提取核心话题信息：

        新闻列表：
        {chr(10).join(news_texts)}

        请返回JSON格式：
        {{
            "topics": [
                {{
                    "main_topic": "核心话题（如：美国大选、AI发展、气候变化、经济政策等）",
                    "keywords": ["关键词1", "关键词2", "关键词3"],
                    "sub_topics": ["子话题1", "子话题2"],
                    "geographic_scope": "地理范围（如：全球、美国、中国、欧洲等）",
                    "topic_category": "话题类别（如：政治、经济、科技、社会等）"
                }}
            ]
        }}

        要求：
        1. 准确识别每条新闻的核心话题
        2. 提取3-5个最重要的关键词
        3. 识别可能的子话题
        4. 判断地理覆盖范围
        5. 确保topics数组长度与输入新闻数量一致
        '''
    
    async def _cluster_by_topic_similarity(self, news_with_topics: List[Dict]) -> List[List[Dict]]:
        """基于话题相似性进行聚类"""
        # 提取所有话题信息用于聚类分析
        topics_info = [news["extracted_topic"] for news in news_with_topics]
        
        prompt = f'''
        分析以下话题信息，将相似的话题聚类在一起：

        话题信息：
        {json.dumps(topics_info[:50], ensure_ascii=False, indent=2)}  # 限制长度避免token溢出

        请返回JSON格式的聚类结果：
        {{
            "clusters": [
                {{
                    "cluster_id": 0,
                    "news_indices": [0, 5, 12],  # 属于该集群的新闻索引
                    "cluster_topic": "集群核心话题",
                    "similarity_reason": "聚类原因说明"
                }}
            ],
            "clustering_strategy": "聚类策略说明"
        }}

        聚类要求：
        1. 将讨论相同或密切相关话题的新闻聚到一起
        2. 考虑主题、关键词、地理范围的相似性
        3. 每个集群至少包含2条新闻，最多包含15条
        4. 集群数量控制在5-20个之间
        5. 为每个集群提供清晰的话题描述
        '''
        
        response = await self._safe_llm_call(prompt, "Topic clustering")
        if not response:
            # 如果聚类失败，创建基础分类
            return self._create_fallback_clusters(news_with_topics)
        
        try:
            clustering_result = json.loads(response.content)
            clusters = []
            
            for cluster_info in clustering_result.get("clusters", []):
                cluster_news = []
                for idx in cluster_info.get("news_indices", []):
                    if 0 <= idx < len(news_with_topics):
                        cluster_news.append(news_with_topics[idx])
                
                if cluster_news:  # 只保留非空集群
                    clusters.append(cluster_news)
            
            return clusters
            
        except Exception as e:
            logger.error(f"Clustering parsing error: {e}")
            return self._create_fallback_clusters(news_with_topics)
    
    async def _generate_cluster_names(self, clusters: List[List[Dict]]) -> Dict[str, List[Dict]]:
        """为集群生成描述性名称"""
        named_clusters = {}
        
        for i, cluster in enumerate(clusters):
            # 提取集群中的关键信息用于命名
            cluster_topics = [news.get("extracted_topic", {}).get("main_topic", "") for news in cluster]
            cluster_keywords = []
            for news in cluster:
                keywords = news.get("extracted_topic", {}).get("keywords", [])
                cluster_keywords.extend(keywords)
            
            # 生成集群名称
            cluster_name = await self._generate_single_cluster_name(
                cluster_topics, cluster_keywords, cluster[:3]  # 只取前3条新闻作为样本
            )
            
            if not cluster_name:
                cluster_name = f"话题集群_{i+1}"
            
            named_clusters[cluster_name] = cluster
        
        return named_clusters
    
    async def _generate_single_cluster_name(self, topics: List[str], keywords: List[str], sample_news: List[Dict]) -> str:
        """生成单个集群的名称"""
        prompt = f'''
        基于以下信息，为这个新闻集群生成一个简洁明确的话题名称：

        集群话题：{list(set(topics))[:5]}
        关键词：{list(set(keywords))[:10]}
        
        样本新闻标题：
        {chr(10).join([news.get("title", "")[:100] for news in sample_news])}

        请返回一个简洁的话题名称（不超过15个字符），例如：
        - "美国大选进展"
        - "AI技术突破" 
        - "气候变化应对"
        - "经济政策调整"
        
        只返回名称，不要其他内容。
        '''
        
        response = await self._safe_llm_call(prompt, "Cluster naming")
        if response:
            return response.content.strip().strip('"\'')
        return ""
```

### 3. 参考内容匹配选择器

```python
class ReferenceBasedTopicSelector:
    """基于参考内容的话题选择器"""
    
    def __init__(self, llm_instance):
        self.llm = llm_instance
    
    async def select_best_topics(self, reference_text: str, topic_clusters: Dict[str, List[Dict]]) -> Dict:
        """
        基于参考文案从话题集群中选择最匹配的话题
        
        Args:
            reference_text: 参考文案
            topic_clusters: 话题集群字典
            
        Returns:
            Dict: 选择结果，包含匹配的话题和新闻
        """
        # Step 1: 分析参考文案的核心特征
        reference_analysis = await self._analyze_reference_content(reference_text)
        
        # Step 2: 计算参考文案与每个话题集群的匹配度
        cluster_scores = await self._calculate_cluster_relevance(
            reference_analysis, topic_clusters
        )
        
        # Step 3: 选择最匹配的话题集群
        selected_topics = await self._select_top_clusters(
            cluster_scores, reference_analysis
        )
        
        # Step 4: 从选中的集群中挑选最佳新闻
        final_selection = await self._select_best_news_from_clusters(
            selected_topics, reference_analysis
        )
        
        return final_selection
    
    async def _analyze_reference_content(self, reference_text: str) -> Dict:
        """深度分析参考文案内容"""
        prompt = f'''
        深度分析以下参考新闻文案，提取详细特征信息：

        参考文案：
        {reference_text}

        请返回JSON格式分析结果：
        {{
            "core_topics": ["核心话题1", "核心话题2"],
            "key_entities": ["关键人物", "关键机构", "关键地点"],
            "event_types": ["事件类型1", "事件类型2"],
            "geographic_focus": ["地理重点区域"],
            "time_frame": "时间框架（recent/ongoing/historical）",
            "content_depth": "内容深度（breaking/analysis/feature/investigation）",
            "writing_style": "写作风格特征",
            "target_audience": "目标受众层次",
            "key_keywords": ["关键词1", "关键词2", "关键词3"],
            "narrative_angle": "叙述角度（第三人称客观/分析性/故事性等）",
            "information_density": "信息密度（high/medium/low）"
        }}

        分析要求：
        1. 准确识别文案的核心主题和关键要素
        2. 分析写作特征和风格特点
        3. 提取可用于匹配的关键信息
        4. 评估内容的复杂度和受众定位
        '''
        
        response = await self._safe_llm_call(prompt, "Reference analysis")
        if response:
            try:
                return json.loads(response.content)
            except:
                return self._create_default_analysis()
        return self._create_default_analysis()
    
    async def _calculate_cluster_relevance(self, reference_analysis: Dict, topic_clusters: Dict[str, List[Dict]]) -> List[Dict]:
        """计算参考文案与每个话题集群的相关度"""
        cluster_scores = []
        
        for cluster_name, cluster_news in topic_clusters.items():
            # 提取集群特征用于匹配
            cluster_sample = cluster_news[:5]  # 取样本进行分析
            
            prompt = f'''
            计算参考文案与话题集群的相关度：

            【参考文案特征】
            - 核心话题: {reference_analysis.get("core_topics", [])}
            - 关键实体: {reference_analysis.get("key_entities", [])}
            - 事件类型: {reference_analysis.get("event_types", [])}
            - 地理焦点: {reference_analysis.get("geographic_focus", [])}
            - 关键词: {reference_analysis.get("key_keywords", [])}

            【话题集群样本】
            集群名称: {cluster_name}
            样本新闻:
            {json.dumps([{"title": news.get("title", ""), "summary": news.get("summary", "")[:200]} for news in cluster_sample], ensure_ascii=False, indent=2)}

            请返回JSON格式的相关度评估：
            {{
                "relevance_score": 0.85,  // 总体相关度 0-1
                "topic_similarity": 0.90,  // 话题相似度
                "entity_overlap": 0.80,    // 实体重叠度
                "geographic_match": 0.85,  // 地理匹配度
                "content_style_match": 0.75, // 内容风格匹配度
                "matching_reasons": ["具体匹配原因1", "具体匹配原因2"],
                "potential_value": 0.88,   // 内容价值潜力
                "recommendation": "strong_match/moderate_match/weak_match"
            }}

            评估要求：
            1. 综合考虑话题、实体、地理、风格等维度
            2. 提供具体的匹配原因说明
            3. 评估内容的新闻价值和创作潜力
            4. 给出明确的匹配推荐等级
            '''
            
            response = await self._safe_llm_call(prompt, "Cluster relevance calculation")
            if response:
                try:
                    score_data = json.loads(response.content)
                    score_data["cluster_name"] = cluster_name
                    score_data["cluster_size"] = len(cluster_news)
                    cluster_scores.append(score_data)
                except:
                    # 如果解析失败，给默认分数
                    cluster_scores.append({
                        "cluster_name": cluster_name,
                        "relevance_score": 0.5,
                        "recommendation": "moderate_match",
                        "cluster_size": len(cluster_news)
                    })
        
        # 按相关度排序
        cluster_scores.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        return cluster_scores
    
    async def _select_top_clusters(self, cluster_scores: List[Dict], reference_analysis: Dict) -> List[Dict]:
        """选择最匹配的话题集群"""
        selected = []
        
        for score_data in cluster_scores:
            # 选择相关度高且推荐等级为strong或moderate的集群
            if (score_data.get("relevance_score", 0) >= 0.6 and 
                score_data.get("recommendation") in ["strong_match", "moderate_match"]):
                selected.append(score_data)
                
                # 限制选择的集群数量
                if len(selected) >= 3:
                    break
        
        return selected
    
    async def _select_best_news_from_clusters(self, selected_clusters: List[Dict], reference_analysis: Dict) -> Dict:
        """从选中的集群中挑选最佳新闻"""
        final_news = []
        
        for cluster_info in selected_clusters:
            cluster_name = cluster_info["cluster_name"]
            # 这里需要从原始集群数据中获取新闻
            # 简化处理，实际实现中需要传递完整的集群数据
            
            # 从每个集群中选择1-2条最佳新闻
            # 基于新闻质量、相关度、时效性等因素选择
            pass
        
        return {
            "selected_news": final_news,
            "selection_strategy": "基于话题聚类的智能选择",
            "cluster_analysis": selected_clusters,
            "reference_match_summary": "匹配度分析总结"
        }
```

### 4. 修正后的完整工作流

```python
class TopicClusteringWorkflow(QuotaAwareWorkflow):
    """基于话题聚类的智能工作流"""
    
    def __init__(self, language: str = "English", retry_config: str = "default"):
        super().__init__(language, retry_config)
        self.rss_parser = ComprehensiveRSSParser()
        self.clustering_engine = TopicClusteringEngine(self.llm)
        self.topic_selector = ReferenceBasedTopicSelector(self.llm)
    
    def create_clustering_workflow(self):
        """创建基于话题聚类的工作流"""
        workflow = StateGraph(ClusteringWorkflowState)
        
        # 新的工作流节点
        workflow.add_node("parse_all_rss", self.parse_all_rss_sources)
        workflow.add_node("cluster_topics", self.perform_topic_clustering)
        workflow.add_node("analyze_reference", self.analyze_reference_content)
        workflow.add_node("select_topics", self.select_matching_topics)
        workflow.add_node("create_content", self.create_content_from_selection)
        
        # 保留现有的后续节点
        workflow.add_node("translate_script", self.translate_script)
        workflow.add_node("polish_script", self.polish_broadcast_text)
        workflow.add_node("detect_language", self.detect_language)
        workflow.add_node("format_output", self.format_final_output)
        
        # 工作流连接
        workflow.set_entry_point("parse_all_rss")
        workflow.add_edge("parse_all_rss", "cluster_topics")
        workflow.add_edge("cluster_topics", "analyze_reference")
        workflow.add_edge("analyze_reference", "select_topics")
        workflow.add_edge("select_topics", "create_content")
        workflow.add_edge("create_content", "translate_script")
        # ... 后续连接保持不变
        
        return workflow
```

## 🎯 优势分析

### 1. **数据驱动的选题**
- 基于全量RSS数据，发现当前真实的热点话题
- 通过聚类发现跨类别的相关主题

### 2. **智能话题匹配**
- LLM深度理解参考文案和新闻内容
- 多维度相关度计算（话题、实体、地理、风格等）

### 3. **动态话题发现** 
- 不局限于预定义分类，能发现新兴话题
- 能发现跨领域的复合话题（如"AI+医疗"、"气候+经济"等）

### 4. **精准内容选择**
- 从话题集群中选择最相关、最有价值的内容
- 确保选题的准确性和创作潜力

这个方案更符合您的需求，通过话题聚类实现真正智能的选题机制！