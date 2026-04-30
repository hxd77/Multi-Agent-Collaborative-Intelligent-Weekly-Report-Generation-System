"""
智能周报生成系统 — 主入口
使用方式: python main.py

运行前请设置环境变量:
  export OPENAI_API_KEY="your-key-here"
  # 或
  export API_PROVIDER="anthropic"
  export ANTHROPIC_API_KEY="your-key-here"
"""

import json
import logging
from datetime import datetime
from orchestrator import Orchestrator
from config import LOG_LEVEL

# ==================== 日志配置 ====================
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("main")


# ==================== 示例数据源 ====================
# 实际使用时，这些数据可以从文件读取、API 获取或命令行传入

SAMPLE_GIT_LOG = """
commit a1b2c3d - 2025-01-20 09:15 - feat: 新增用户注册接口，支持手机号和邮箱两种方式
commit e4f5g6h - 2025-01-20 14:30 - fix: 修复登录页面在 Safari 下的样式错位问题 (#342)
commit i7j8k9l - 2025-01-21 10:00 - refactor: 重构订单模块的数据库查询，查询性能提升 40%
commit m1n2o3p - 2025-01-21 16:45 - docs: 更新 API 文档，补充认证接口的错误码说明
commit q4r5s6t - 2025-01-22 11:20 - feat: 实现商品搜索的模糊匹配和拼音搜索功能
commit u7v8w9x - 2025-01-23 09:00 - fix: 修复订单导出 CSV 时中文乱码的问题
commit y1z2a3b - 2025-01-23 15:30 - feat: 对接第三方支付平台（微信支付）回调接口
commit c4d5e6f - 2025-01-24 10:00 - test: 为支付模块补充单元测试，覆盖率从 65% 提升至 88%
commit g7h8i9j - 2025-01-24 14:00 - chore: 升级 Node.js 依赖，修复 3 个安全漏洞
"""

SAMPLE_MEETING_NOTES = """
【周一 - 产品需求评审会】(2025-01-20 10:00-11:30)
参与人：产品组、前端组、后端组
讨论内容：
1. Q1 新功能规划：确认要做"智能推荐"模块，预计 2 月底上线
2. 用户反馈处理：近期收到较多关于搜索体验差的反馈，优先级提升
3. 技术方案待定：推荐算法选型需要调研，下周出方案

【周三 - 技术分享会】(2025-01-22 15:00-16:00)
分享人：张三
主题：Redis 缓存最佳实践
收获：学到了缓存穿透和雪崩的解决方案，计划应用到搜索模块

【周五 - Sprint Review】(2025-01-24 16:00-17:00)
本轮 Sprint 完成情况：
- 用户注册优化：已完成 ✅
- 订单模块重构：已完成 ✅
- 支付对接：进行中（80%），等待微信商户审核
- 搜索优化：已完成 ✅
下轮 Sprint 重点：智能推荐模块启动
"""

SAMPLE_TASKS = """
本周任务列表：
1. [已完成] JIRA-1234 用户注册接口开发
2. [已完成] JIRA-1235 订单查询性能优化
3. [已完成] JIRA-1236 搜索功能增强（模糊匹配+拼音）
4. [进行中] JIRA-1237 微信支付对接 — blocked: 等待微信商户号审核通过
5. [已完成] JIRA-1238 支付模块单元测试补充
6. [未开始] JIRA-1239 智能推荐模块技术调研 — 计划下周启动
"""


def save_report(report: str, filename: str = None):
    """保存周报到文件"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"weekly_report_{timestamp}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info(f"📄 周报已保存到: {filename}")
    return filename


def save_execution_log(results: dict, filename: str = None):
    """保存执行日志（包含中间结果，便于调试）"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"execution_log_{timestamp}.json"

    log_data = {
        "metadata": results["metadata"],
        "execution_log": results["metadata"].get("execution_log", []),
        "intermediate_results": {
            "collected_items": results.get("intermediate", {}).get("collected", {}),
            "analysis_report": results.get("intermediate", {}).get("analysis", {}),
        },
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)
    logger.info(f"📋 执行日志已保存到: {filename}")
    return filename


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("🤖 智能周报生成系统 v1.0")
    print("   多 Agent 协作 | 自动采集 → 智能分析 → 一键生成")
    print("=" * 60 + "\n")

    # 组装数据源
    raw_sources = {
        "Git 提交记录": SAMPLE_GIT_LOG,
        "会议纪要": SAMPLE_MEETING_NOTES,
        "任务列表": SAMPLE_TASKS,
    }

    # 创建编排器并运行流水线
    orchestrator = Orchestrator()
    results = orchestrator.run(raw_sources, author_name="张三")

    if results["status"] == "success":
        # 保存最终周报
        report_file = save_report(results["report"])

        # 保存执行日志
        log_file = save_execution_log(results)

        # 在终端展示周报预览
        print("\n" + "=" * 60)
        print("📄 生成的周报预览：")
        print("=" * 60)
        print(results["report"])
        print("\n" + "=" * 60)
        print(f"✅ 周报文件: {report_file}")
        print(f"📋 执行日志: {log_file}")
        print(f"⏱️  总耗时: {results['metadata']['total_time_seconds']}s")
        print(f"🔢 Token 消耗: {results['metadata']['total_tokens']}")
        print("=" * 60)
    else:
        print(f"\n❌ 生成失败: {results.get('error', '未知错误')}")
        print("请检查 API Key 配置和网络连接")


if __name__ == "__main__":
    main()