"""
Orchestrator 编排器 — 串联三个 Agent 的执行流程，管理上下文传递和异常处理
"""

import json
import time
import logging
from datetime import datetime
from llm_client import LLMClient
from agents import CollectorAgent, AnalyzerAgent, WriterAgent

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    编排器：按顺序调用 采集→分析→撰写 三个 Agent，
    并在每个环节间做数据校验、日志记录和异常处理。
    """

    def __init__(self):
        self.llm = LLMClient()
        self.collector = CollectorAgent(self.llm)
        self.analyzer = AnalyzerAgent(self.llm)
        self.writer = WriterAgent(self.llm)
        self.execution_log = []

    def run(self, raw_sources: dict[str, str], author_name: str = "团队成员") -> dict:
        """
        执行完整的周报生成流水线

        Args:
            raw_sources: 原始数据源字典 {"源名称": "原始文本"}
            author_name: 报告人姓名

        Returns:
            包含最终周报和执行元数据的字典
        """
        start_time = time.time()
        logger.info("=" * 60)
        logger.info("🚀 周报生成流水线启动")
        logger.info("=" * 60)

        results = {
            "status": "success",
            "report": "",
            "metadata": {
                "start_time": datetime.now().isoformat(),
                "author": author_name,
                "sources_count": len(raw_sources),
            },
            "intermediate": {},  # 保存中间结果，便于调试
        }

        try:
            # ========== 阶段 1: 采集 ==========
            logger.info("\n📥 [阶段 1/3] 采集 Agent 启动...")
            step_start = time.time()

            collected_data = self.collector.run(raw_sources)
            self._validate_collected_data(collected_data)

            step_time = time.time() - step_start
            results["intermediate"]["collected"] = collected_data
            self._log_step("采集", step_time, collected_data["total_count"])
            logger.info(f"✅ 采集完成 | 耗时: {step_time:.1f}s | 条目数: {collected_data['total_count']}")

            # ========== 阶段 2: 分析 ==========
            logger.info("\n🧠 [阶段 2/3] 分析 Agent 启动...")
            step_start = time.time()

            analysis_report = self.analyzer.run(collected_data)
            self._validate_analysis_report(analysis_report)

            step_time = time.time() - step_start
            results["intermediate"]["analysis"] = analysis_report
            self._log_step("分析", step_time)
            logger.info(f"✅ 分析完成 | 耗时: {step_time:.1f}s")

            # ========== 阶段 3: 撰写 ==========
            logger.info("\n✍️ [阶段 3/3] 撰写 Agent 启动...")
            step_start = time.time()

            final_report = self.writer.run(analysis_report, author_name)

            step_time = time.time() - step_start
            results["report"] = final_report
            self._log_step("撰写", step_time)
            logger.info(f"✅ 撰写完成 | 耗时: {step_time:.1f}s | 报告长度: {len(final_report)} 字符")

        except Exception as e:
            logger.error(f"❌ 流水线执行失败: {e}")
            results["status"] = "failed"
            results["error"] = str(e)

        # ========== 汇总 ==========
        total_time = time.time() - start_time
        results["metadata"]["total_time_seconds"] = round(total_time, 2)
        results["metadata"]["total_tokens"] = self.llm.total_tokens_used
        results["metadata"]["execution_log"] = self.execution_log

        logger.info("\n" + "=" * 60)
        logger.info(f"🏁 流水线执行完毕 | 状态: {results['status']}")
        logger.info(f"   总耗时: {total_time:.1f}s | 总 tokens: {self.llm.total_tokens_used}")
        logger.info("=" * 60)

        return results

    def _validate_collected_data(self, data: dict):
        """校验采集 Agent 的输出格式"""
        if "items" not in data:
            raise ValueError("采集 Agent 输出缺少 'items' 字段")
        if not isinstance(data["items"], list):
            raise ValueError("'items' 字段应为列表类型")
        if len(data["items"]) == 0:
            logger.warning("⚠️ 采集 Agent 未提取到任何工作条目，分析结果可能为空")

    def _validate_analysis_report(self, report: dict):
        """校验分析 Agent 的输出格式"""
        required_keys = ["achievements", "risks", "next_week_plan"]
        for key in required_keys:
            if key not in report:
                raise ValueError(f"分析报告缺少必要字段: '{key}'")

    def _log_step(self, step_name: str, duration: float, item_count: int = None):
        """记录执行步骤日志"""
        log_entry = {
            "step": step_name,
            "duration_seconds": round(duration, 2),
            "timestamp": datetime.now().isoformat(),
        }
        if item_count is not None:
            log_entry["item_count"] = item_count
        self.execution_log.append(log_entry)