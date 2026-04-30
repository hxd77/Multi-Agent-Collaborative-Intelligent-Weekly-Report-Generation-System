"""
LLM 客户端抽象层 — 统一封装 OpenAI 和 Anthropic API 调用
"""

import json
import logging
from config import API_PROVIDER, OPENAI_API_KEY, ANTHROPIC_API_KEY, MODEL_NAME, MAX_RETRIES

logger = logging.getLogger(__name__)


class LLMClient:
    """统一的 LLM 调用接口，支持 OpenAI 和 Anthropic 双后端"""

    def __init__(self):
        self.provider = API_PROVIDER
        self.model = MODEL_NAME
        self.total_tokens_used = 0

        if self.provider == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=OPENAI_API_KEY)
        elif self.provider == "anthropic":
            import anthropic
            self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        else:
            raise ValueError(f"不支持的 API 提供商: {self.provider}")

        logger.info(f"LLM 客户端初始化完成 | 提供商: {self.provider} | 模型: {self.model}")

    def call(self, system_prompt: str, user_message: str, temperature: float = 0.3) -> str:
        """
        调用 LLM 并返回文本响应

        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            temperature: 生成温度（越低越确定性）

        Returns:
            LLM 的文本响应
        """
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                if self.provider == "openai":
                    return self._call_openai(system_prompt, user_message, temperature)
                else:
                    return self._call_anthropic(system_prompt, user_message, temperature)
            except Exception as e:
                logger.warning(f"LLM 调用失败 (第 {attempt}/{MAX_RETRIES} 次): {e}")
                if attempt == MAX_RETRIES:
                    raise RuntimeError(f"LLM 调用在 {MAX_RETRIES} 次重试后仍然失败: {e}")

    def _call_openai(self, system_prompt: str, user_message: str, temperature: float) -> str:
        """调用 OpenAI API"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            response_format={"type": "json_object"} if "json" in system_prompt.lower()[:200] else None,
        )
        tokens = response.usage.total_tokens if response.usage else 0
        self.total_tokens_used += tokens
        logger.info(f"OpenAI 调用完成 | tokens: {tokens} | 累计: {self.total_tokens_used}")
        return response.choices[0].message.content

    def _call_anthropic(self, system_prompt: str, user_message: str, temperature: float) -> str:
        """调用 Anthropic API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
        )
        tokens = response.usage.input_tokens + response.usage.output_tokens
        self.total_tokens_used += tokens
        logger.info(f"Anthropic 调用完成 | tokens: {tokens} | 累计: {self.total_tokens_used}")
        return response.content[0].text

    def call_json(self, system_prompt: str, user_message: str, temperature: float = 0.2) -> dict:
        """
        调用 LLM 并解析 JSON 响应

        Returns:
            解析后的 Python 字典
        """
        raw_response = self.call(system_prompt, user_message, temperature)

        # 清理可能的 markdown 代码块包裹
        cleaned = raw_response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析失败: {e}\n原始响应: {raw_response[:500]}")
            raise ValueError(f"LLM 返回了无效的 JSON: {e}")