#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Optimizer
性能优化器 - 智能工作流性能监控和优化
"""
import time
import psutil
import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

from core.logger.logger_config import get_logger

logger = get_logger("performance_optimizer")


@dataclass
class PerformanceMetrics:
    """性能指标"""
    timestamp: datetime
    cpu_usage: float
    memory_usage_mb: float
    memory_percent: float
    disk_io: Dict[str, Any]
    network_io: Dict[str, Any]
    active_connections: int
    thread_count: int


@dataclass
class WorkflowPerformance:
    """工作流性能数据"""
    phase_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    memory_peak_mb: Optional[float] = None
    cpu_peak_percent: Optional[float] = None
    llm_calls: int = 0
    rss_requests: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class PerformanceOptimizer:
    """性能优化器"""
    
    def __init__(self):
        self.metrics_history: List[PerformanceMetrics] = []
        self.workflow_performances: List[WorkflowPerformance] = []
        self.optimization_recommendations: List[str] = []
        self.monitoring_active = False
        
        # 性能阈值
        self.thresholds = {
            "max_memory_mb": 1024,      # 最大内存使用 1GB
            "max_cpu_percent": 80,      # 最大CPU使用率 80%
            "max_phase_duration": 300,  # 单阶段最大耗时 5分钟
            "max_total_duration": 600,  # 总流程最大耗时 10分钟
            "max_concurrent_tasks": 5,  # 最大并发任务数
        }
    
    def start_monitoring(self, interval_seconds: int = 5):
        """开始性能监控"""
        logger.info("Starting performance monitoring")
        self.monitoring_active = True
        
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    metrics = self._collect_system_metrics()
                    self.metrics_history.append(metrics)
                    
                    # 保持历史记录在合理范围内
                    if len(self.metrics_history) > 720:  # 保留1小时的数据（5s间隔）
                        self.metrics_history.pop(0)
                    
                    # 检查性能警告
                    self._check_performance_warnings(metrics)
                    
                    await asyncio.sleep(interval_seconds)
                    
                except Exception as e:
                    logger.error(f"Performance monitoring error: {e}")
                    await asyncio.sleep(interval_seconds)
        
        # 启动监控任务
        asyncio.create_task(monitor_loop())
    
    def stop_monitoring(self):
        """停止性能监控"""
        logger.info("Stopping performance monitoring")
        self.monitoring_active = False
    
    def start_workflow_phase(self, phase_name: str) -> str:
        """开始工作流阶段监控"""
        performance = WorkflowPerformance(
            phase_name=phase_name,
            start_time=datetime.now()
        )
        self.workflow_performances.append(performance)
        
        phase_id = f"{phase_name}_{len(self.workflow_performances)}"
        logger.debug(f"Started monitoring phase: {phase_name}")
        return phase_id
    
    def end_workflow_phase(self, phase_name: str, llm_calls: int = 0, rss_requests: int = 0, errors: List[str] = None):
        """结束工作流阶段监控"""
        for performance in reversed(self.workflow_performances):
            if performance.phase_name == phase_name and performance.end_time is None:
                performance.end_time = datetime.now()
                performance.duration_seconds = (performance.end_time - performance.start_time).total_seconds()
                performance.llm_calls = llm_calls
                performance.rss_requests = rss_requests
                if errors:
                    performance.errors.extend(errors)
                
                # 记录峰值性能数据
                if self.metrics_history:
                    recent_metrics = self.metrics_history[-10:]  # 最近10个数据点
                    performance.memory_peak_mb = max(m.memory_usage_mb for m in recent_metrics)
                    performance.cpu_peak_percent = max(m.cpu_usage for m in recent_metrics)
                
                logger.debug(f"Ended monitoring phase: {phase_name} (duration: {performance.duration_seconds:.2f}s)")
                break
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        if not self.workflow_performances:
            return {"message": "No workflow performance data available"}
        
        total_duration = sum(p.duration_seconds or 0 for p in self.workflow_performances)
        total_llm_calls = sum(p.llm_calls for p in self.workflow_performances)
        total_rss_requests = sum(p.rss_requests for p in self.workflow_performances)
        total_errors = sum(len(p.errors) for p in self.workflow_performances)
        
        # 当前系统状态
        current_metrics = self._collect_system_metrics()
        
        # 最慢的阶段
        slowest_phase = max(self.workflow_performances, key=lambda p: p.duration_seconds or 0)
        
        # 内存使用最高的阶段
        memory_peak_phase = max(
            (p for p in self.workflow_performances if p.memory_peak_mb), 
            key=lambda p: p.memory_peak_mb or 0,
            default=None
        )
        
        return {
            "timestamp": datetime.now().isoformat(),
            "workflow_summary": {
                "total_phases": len(self.workflow_performances),
                "total_duration_seconds": total_duration,
                "total_llm_calls": total_llm_calls,
                "total_rss_requests": total_rss_requests,
                "total_errors": total_errors,
                "average_phase_duration": total_duration / len(self.workflow_performances) if self.workflow_performances else 0
            },
            "performance_highlights": {
                "slowest_phase": {
                    "name": slowest_phase.phase_name,
                    "duration_seconds": slowest_phase.duration_seconds
                } if slowest_phase.duration_seconds else None,
                "memory_peak_phase": {
                    "name": memory_peak_phase.phase_name,
                    "memory_peak_mb": memory_peak_phase.memory_peak_mb
                } if memory_peak_phase else None
            },
            "current_system_status": {
                "cpu_usage_percent": current_metrics.cpu_usage,
                "memory_usage_mb": current_metrics.memory_usage_mb,
                "memory_percent": current_metrics.memory_percent,
                "active_connections": current_metrics.active_connections,
                "thread_count": current_metrics.thread_count
            },
            "optimization_recommendations": self.optimization_recommendations,
            "performance_trends": self._analyze_performance_trends()
        }
    
    def optimize_workflow_configuration(self) -> Dict[str, Any]:
        """基于性能数据优化工作流配置"""
        recommendations = []
        config_updates = {}
        
        if not self.workflow_performances:
            return {
                "recommendations": ["No performance data available for optimization"],
                "config_updates": {}
            }
        
        # 分析RSS解析性能
        rss_phases = [p for p in self.workflow_performances if "rss" in p.phase_name.lower()]
        if rss_phases:
            avg_rss_duration = sum(p.duration_seconds or 0 for p in rss_phases) / len(rss_phases)
            if avg_rss_duration > 60:  # RSS解析超过1分钟
                recommendations.append("RSS解析耗时较长，建议减少并发源数量或增加超时时间")
                config_updates["max_news_sources"] = min(15, config_updates.get("max_news_sources", 20))
                config_updates["rss_timeout"] = 20
        
        # 分析LLM调用性能
        llm_heavy_phases = [p for p in self.workflow_performances if p.llm_calls > 5]
        if llm_heavy_phases:
            total_llm_calls = sum(p.llm_calls for p in llm_heavy_phases)
            if total_llm_calls > 50:
                recommendations.append("LLM调用次数过多，建议启用缓存或减少重试次数")
                config_updates["enable_llm_cache"] = True
                config_updates["max_retries"] = 2
        
        # 分析内存使用
        high_memory_phases = [p for p in self.workflow_performances if (p.memory_peak_mb or 0) > 512]
        if high_memory_phases:
            recommendations.append("内存使用较高，建议分批处理新闻或减少并发数")
            config_updates["batch_size"] = 50
            config_updates["max_concurrent_clusters"] = 3
        
        # 分析总体性能
        total_duration = sum(p.duration_seconds or 0 for p in self.workflow_performances)
        if total_duration > self.thresholds["max_total_duration"]:
            recommendations.append("总体流程耗时过长，建议优化慢速阶段或启用并行处理")
            config_updates["enable_parallel_processing"] = True
        
        # 错误率分析
        error_rate = sum(len(p.errors) for p in self.workflow_performances) / len(self.workflow_performances)
        if error_rate > 0.1:
            recommendations.append("错误率较高，建议增加重试次数和错误恢复机制")
            config_updates["max_retries"] = 3
            config_updates["enable_graceful_degradation"] = True
        
        return {
            "recommendations": recommendations,
            "config_updates": config_updates,
            "performance_score": self._calculate_performance_score()
        }
    
    def get_bottleneck_analysis(self) -> Dict[str, Any]:
        """获取性能瓶颈分析"""
        if not self.workflow_performances:
            return {"message": "No performance data for bottleneck analysis"}
        
        # 按阶段分组分析
        phase_stats = {}
        for performance in self.workflow_performances:
            phase = performance.phase_name
            if phase not in phase_stats:
                phase_stats[phase] = {
                    "count": 0,
                    "total_duration": 0,
                    "max_duration": 0,
                    "total_memory": 0,
                    "max_memory": 0,
                    "total_llm_calls": 0,
                    "total_errors": 0
                }
            
            stats = phase_stats[phase]
            stats["count"] += 1
            stats["total_duration"] += performance.duration_seconds or 0
            stats["max_duration"] = max(stats["max_duration"], performance.duration_seconds or 0)
            stats["total_memory"] += performance.memory_peak_mb or 0
            stats["max_memory"] = max(stats["max_memory"], performance.memory_peak_mb or 0)
            stats["total_llm_calls"] += performance.llm_calls
            stats["total_errors"] += len(performance.errors)
        
        # 计算平均值并识别瓶颈
        bottlenecks = []
        for phase, stats in phase_stats.items():
            avg_duration = stats["total_duration"] / stats["count"]
            avg_memory = stats["total_memory"] / stats["count"]
            
            if avg_duration > 60:  # 平均耗时超过1分钟
                bottlenecks.append({
                    "type": "duration",
                    "phase": phase,
                    "value": avg_duration,
                    "description": f"{phase} 阶段平均耗时 {avg_duration:.1f}秒"
                })
            
            if avg_memory > 256:  # 平均内存使用超过256MB
                bottlenecks.append({
                    "type": "memory",
                    "phase": phase,
                    "value": avg_memory,
                    "description": f"{phase} 阶段平均内存使用 {avg_memory:.1f}MB"
                })
            
            if stats["total_llm_calls"] > stats["count"] * 10:  # 平均LLM调用超过10次
                bottlenecks.append({
                    "type": "llm_calls",
                    "phase": phase,
                    "value": stats["total_llm_calls"] / stats["count"],
                    "description": f"{phase} 阶段平均LLM调用 {stats['total_llm_calls'] / stats['count']:.1f}次"
                })
        
        # 按严重程度排序
        bottlenecks.sort(key=lambda x: x["value"], reverse=True)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "phase_statistics": phase_stats,
            "identified_bottlenecks": bottlenecks,
            "recommendations": self._generate_bottleneck_recommendations(bottlenecks)
        }
    
    def _collect_system_metrics(self) -> PerformanceMetrics:
        """收集系统性能指标"""
        import os
        
        # CPU使用率
        cpu_usage = psutil.cpu_percent(interval=0.1)
        
        # 内存使用情况
        memory = psutil.virtual_memory()
        process = psutil.Process(os.getpid())
        process_memory = process.memory_info()
        
        # 磁盘和网络IO
        disk_io = psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else {}
        network_io = psutil.net_io_counters()._asdict() if psutil.net_io_counters() else {}
        
        # 连接和线程信息
        try:
            connections = len(process.connections())
        except:
            connections = 0
        
        return PerformanceMetrics(
            timestamp=datetime.now(),
            cpu_usage=cpu_usage,
            memory_usage_mb=process_memory.rss / 1024 / 1024,
            memory_percent=memory.percent,
            disk_io=disk_io,
            network_io=network_io,
            active_connections=connections,
            thread_count=process.num_threads()
        )
    
    def _check_performance_warnings(self, metrics: PerformanceMetrics):
        """检查性能警告"""
        warnings = []
        
        if metrics.memory_usage_mb > self.thresholds["max_memory_mb"]:
            warnings.append(f"内存使用过高: {metrics.memory_usage_mb:.1f}MB > {self.thresholds['max_memory_mb']}MB")
        
        if metrics.cpu_usage > self.thresholds["max_cpu_percent"]:
            warnings.append(f"CPU使用率过高: {metrics.cpu_usage:.1f}% > {self.thresholds['max_cpu_percent']}%")
        
        if warnings:
            logger.warning(f"Performance warnings: {'; '.join(warnings)}")
    
    def _analyze_performance_trends(self) -> Dict[str, Any]:
        """分析性能趋势"""
        if len(self.metrics_history) < 10:
            return {"message": "Insufficient data for trend analysis"}
        
        recent_metrics = self.metrics_history[-10:]
        older_metrics = self.metrics_history[-20:-10] if len(self.metrics_history) >= 20 else self.metrics_history[:-10]
        
        if not older_metrics:
            return {"message": "Insufficient historical data"}
        
        # 计算趋势
        recent_avg_cpu = sum(m.cpu_usage for m in recent_metrics) / len(recent_metrics)
        older_avg_cpu = sum(m.cpu_usage for m in older_metrics) / len(older_metrics)
        cpu_trend = "increasing" if recent_avg_cpu > older_avg_cpu * 1.1 else "decreasing" if recent_avg_cpu < older_avg_cpu * 0.9 else "stable"
        
        recent_avg_memory = sum(m.memory_usage_mb for m in recent_metrics) / len(recent_metrics)
        older_avg_memory = sum(m.memory_usage_mb for m in older_metrics) / len(older_metrics)
        memory_trend = "increasing" if recent_avg_memory > older_avg_memory * 1.1 else "decreasing" if recent_avg_memory < older_avg_memory * 0.9 else "stable"
        
        return {
            "cpu_usage_trend": cpu_trend,
            "memory_usage_trend": memory_trend,
            "recent_avg_cpu": recent_avg_cpu,
            "recent_avg_memory": recent_avg_memory
        }
    
    def _calculate_performance_score(self) -> float:
        """计算性能评分（0-100）"""
        if not self.workflow_performances:
            return 0.0
        
        score = 100.0
        
        # 基于总耗时的评分
        total_duration = sum(p.duration_seconds or 0 for p in self.workflow_performances)
        if total_duration > self.thresholds["max_total_duration"]:
            score -= 20
        elif total_duration > self.thresholds["max_total_duration"] * 0.8:
            score -= 10
        
        # 基于内存使用的评分
        max_memory = max((p.memory_peak_mb or 0 for p in self.workflow_performances), default=0)
        if max_memory > self.thresholds["max_memory_mb"]:
            score -= 15
        elif max_memory > self.thresholds["max_memory_mb"] * 0.8:
            score -= 8
        
        # 基于错误率的评分
        error_rate = sum(len(p.errors) for p in self.workflow_performances) / len(self.workflow_performances)
        if error_rate > 0.2:
            score -= 25
        elif error_rate > 0.1:
            score -= 15
        elif error_rate > 0.05:
            score -= 8
        
        # 基于LLM调用效率的评分
        avg_llm_calls = sum(p.llm_calls for p in self.workflow_performances) / len(self.workflow_performances)
        if avg_llm_calls > 20:
            score -= 10
        elif avg_llm_calls > 15:
            score -= 5
        
        return max(0.0, min(100.0, score))
    
    def _generate_bottleneck_recommendations(self, bottlenecks: List[Dict]) -> List[str]:
        """生成瓶颈优化建议"""
        recommendations = []
        
        duration_bottlenecks = [b for b in bottlenecks if b["type"] == "duration"]
        memory_bottlenecks = [b for b in bottlenecks if b["type"] == "memory"]
        llm_bottlenecks = [b for b in bottlenecks if b["type"] == "llm_calls"]
        
        if duration_bottlenecks:
            slowest = duration_bottlenecks[0]
            recommendations.append(f"优化 {slowest['phase']} 阶段的执行效率，考虑并行处理或算法优化")
        
        if memory_bottlenecks:
            memory_heavy = memory_bottlenecks[0]
            recommendations.append(f"优化 {memory_heavy['phase']} 阶段的内存使用，考虑分批处理或数据压缩")
        
        if llm_bottlenecks:
            llm_heavy = llm_bottlenecks[0]
            recommendations.append(f"优化 {llm_heavy['phase']} 阶段的LLM调用，考虑缓存或批量处理")
        
        if len(bottlenecks) > 3:
            recommendations.append("系统存在多个性能瓶颈，建议进行全面性能调优")
        
        return recommendations


# 全局性能优化器实例
global_optimizer = PerformanceOptimizer()