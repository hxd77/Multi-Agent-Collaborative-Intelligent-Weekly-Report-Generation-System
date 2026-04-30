"""
三个专职 Agent 的实现 — 采集、分析、撰写
每个 Agent 遵循单一职责原则，拥有独立的系统提示词和输入/输出契约
"""

import json
import logging
from llm_client import LLMClient
from config import COLLECTOR_SYSTEM_PROMPT, ANALYZER_SYSTEM_PROMPT, WRITER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class CollectorAgent:
    """
    采集 Agent — 从多数据源中提取并结构化工作信息

    输入: 原始文本（Git 日志、会议笔记、任务列表等）
    输出: 结构化的工作条目列表（JSON）
    """

    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.name = "采集 Agent"

    def run(self, raw_sources: dict[str, str]) -> dict:
        """
        处理多个数据源，提取并合并工作条目

        Args:
            raw_sources: 数据源字典，格式为 {"源名称": "原始文本内容"}
                示例: {"git_log": "...", "meeting_notes": "...", "tasks": "..."}

        Returns:
            包含所有结构化工作条目的字典 {"items": [...]}
        """
        logger.info(f"[{self.name}] 开始处理 {len(raw_sources)} 个数据源")
        all_items = []

        for source_name, content in raw_sources.items():
            if not content.strip():
                logger.warning(f"[{self.name}] 数据源 '{source_name}' 为空，跳过")
                continue

            logger.info(f"[{self.name}] 正在处理数据源: {source_name} ({len(content)} 字符)")

            user_message = (
                f"以下是来自【{source_name}】的原始工作记录，请提取并结构化其中的工作事项：\n\n"
                f"{content}"
            )

            try:
                result = self.llm.call_json(COLLECTOR_SYSTEM_PROMPT, user_message)
                items = result.get("items", [])
                # 给每个条目标记来源
                for item in items:
                    item["source"] = source_name
                all_items.extend(items)
                logger.info(f"[{self.name}] 从 '{source_name}' 提取了 {len(items)} 条工作事项")
            except Exception as e:
                logger.error(f"[{self.name}] 处理 '{source_name}' 时出错: {e}")
                continue

        # 按日期排序
        all_items.sort(key=lambda x: x.get("date", "unknown"))

        output = {"items": all_items, "total_count": len(all_items)}
        logger.info(f"[{self.name}] 采集完成，共 {len(all_items)} 条工作事项")
        return output


class AnalyzerAgent:
    """
    分析 Agent — 对工作条目进行深度分析、归类和关联推理

    输入: 采集 Agent 输出的结构化工作条目
    输出: 四维度分析报告（成果/进行中/风险/计划）
    """

    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.name = "分析 Agent"

    def run(self, collected_data: dict) -> dict:
        """
        对工作条目进行多维度分析

        Args:
            collected_data: 采集 Agent 的输出 {"items": [...], "total_count": N}

        Returns:
            结构化的分析报告
        """
        logger.info(f"[{self.name}] 开始分析 {collected_data['total_count']} 条工作事项")

        user_message = (
            f"以下是本周的工作条目列表（共 {collected_data['total_count']} 条），"
            f"请按照要求进行深度分析：\n\n"
            f"{json.dumps(collected_data['items'], ensure_ascii=False, indent=2)}"
        )

        try:
            result = self.llm.call_json(ANALYZER_SYSTEM_PROMPT, user_message)
            logger.info(
                f"[{self.name}] 分析完成 | "
                f"成果: {len(result.get('achievements', []))} 项 | "
                f"风险: {len(result.get('risks', []))} 项 | "
                f"下周计划: {len(result.get('next_week_plan', []))} 项"
            )
            return result
        except Exception as e:
            logger.error(f"[{self.name}] 分析失败: {e}")
            raise


class WriterAgent:
    """
    撰写 Agent — 基于分析报告生成最终的周报文档

    输入: 分析 Agent 输出的分析报告
    输出: 格式化的周报文本（Markdown）
    """

    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.name = "撰写 Agent"

    def run(self, analysis_report: dict, author_name: str = "团队成员") -> str:
        """
        生成最终周报

        Args:
            analysis_report: 分析 Agent 的输出
            author_name: 报告人姓名

        Returns:
            Markdown 格式的周报文本
        """
        logger.info(f"[{self.name}] 开始生成周报")

        user_message = (
            f"请基于以下分析报告，生成一份完整的工作周报。\n"
            f"报告人：{author_name}\n\n"
            f"分析报告：\n{json.dumps(analysis_report, ensure_ascii=False, indent=2)}"
        )

        try:
            report = self.llm.call(WRITER_SYSTEM_PROMPT, user_message, temperature=0.4)
            logger.info(f"[{self.name}] 周报生成完成，共 {len(report)} 字符")
            return report
        except Exception as e:
            logger.error(f"[{self.name}] 周报生成失败: {e}")
            raise