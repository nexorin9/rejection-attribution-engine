"""LLM helper for generating appeal text prompts.

This module provides LLM integration for appeal text generation.
It's optional - the system works without API keys using template-based fallback.
"""

import os
from typing import Optional
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


class LLMHelper:
    """LLM 申诉文案辅助模块

    提供：
    - API key 管理（从 .env 读取）
    - 申诉文案提示生成
    - 无 key 时的降级处理
    """

    def __init__(self):
        self.api_key: Optional[str] = None
        self._load_env()

    def _load_env(self) -> None:
        """从 .env 加载 API key"""
        # 尝试从项目目录加载
        project_dir = Path(__file__).parent.parent
        env_path = project_dir / '.env'

        if env_path.exists() and load_dotenv:
            load_dotenv(env_path)
        elif load_dotenv:
            load_dotenv()

        self.api_key = os.environ.get('OPENAI_API_KEY')

    def load_api_key(self) -> Optional[str]:
        """获取 API key

        返回：
            API key 字符串或 None
        """
        return self.api_key

    def has_api_key(self) -> bool:
        """检查是否配置了 API key"""
        return self.api_key is not None and len(self.api_key) > 0

    def generate_appeal_prompt(
        self,
        dept: str,
        amount: float,
        reason_category: str,
        rejection_count: int = 1
    ) -> str:
        """生成申诉文案提示

        参数：
            dept: 科室名称
            amount: 拒付总金额
            reason_category: 原因分类代码
            rejection_count: 拒付笔数

        返回：
            提示字符串，用于 LLM 生成正式申诉文案
        """
        # 原因分类映射
        reason_map = {
            'RC001': '检查项目不在医保目录内',
            'RC002': '费用明细与医嘱不一致',
            'RC003': '超出医保支付范围',
            'UNKNOWN': '需进一步核实'
        }

        reason_text = reason_map.get(reason_category, '需进一步核实')

        prompt = f"""请为以下医保拒付情况生成正式申诉文案：

科室：{dept}
拒付总金额：¥{amount:.2f}
拒付笔数：{rejection_count} 笔
原因分类：{reason_text}

要求：
1. 使用中性、专业的表述
2. 客观说明归因情况
3. 提出合理的申诉理由
4. 语气符合医院与医保部门沟通惯例
5. 字数控制在 300 字以内

输出格式：直接输出文案正文，不要加标题或落款。
"""
        return prompt

    def call_llm(self, prompt: str) -> Optional[str]:
        """调用 LLM API 生成文案

        参数：
            prompt: 提示字符串

        返回：
            LLM 生成的文案或 None（无 key 或调用失败时）
        """
        if not self.has_api_key():
            return None

        try:
            import openai
        except ImportError:
            return None

        try:
            client = openai.OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model='gpt-3.5-turbo',
                messages=[
                    {'role': 'system', 'content': '你是一个医院医保办工作人员，擅长撰写专业的医保申诉文案。'},
                    {'role': 'user', 'content': prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception:
            return None

    def generate_with_fallback(
        self,
        dept: str,
        amount: float,
        reason_category: str,
        rejection_count: int = 1
    ) -> str:
        """生成申诉文案（有 API key 用 LLM，否则用模板）

        参数：
            dept: 科室名称
            amount: 拒付总金额
            reason_category: 原因分类代码
            rejection_count: 拒付笔数

        返回：
            生成的文案字符串
        """
        if self.has_api_key():
            prompt = self.generate_appeal_prompt(dept, amount, reason_category, rejection_count)
            result = self.call_llm(prompt)
            if result:
                return result

        # 降级到模板
        return self._generate_template(dept, amount, reason_category, rejection_count)

    def _generate_template(
        self,
        dept: str,
        amount: float,
        reason_category: str,
        rejection_count: int
    ) -> str:
        """使用模板生成申诉文案（无 API key 时）"""
        reason_map = {
            'RC001': '经核实，相关检查项目均符合医保诊疗项目目录规定，建议核实医保平台编码对应关系。',
            'RC002': '经核对，相关费用明细与医嘱记录一致，建议提供完整病历资料以便进一步说明。',
            'RC003': '经查，相关诊疗项目属于医保支付范围，建议提供具体审批依据。',
            'UNKNOWN': '经初步核查，暂未发现明显违规情况，建议提供补充材料以便全面审核。'
        }

        reason_text = reason_map.get(reason_category, reason_map['UNKNOWN'])

        template = f"""关于{dept}科室医保拒付问题的申诉说明

我科室收到贵局关于{rejection_count}笔医保拒付的通知，拒付总金额为¥{amount:.2f}。经认真核查，现说明如下：

{reason_text}

我科室将进一步加强医保政策学习，确保今后诊疗行为符合相关规定。恳请贵局重新审核上述拒付记录。

此致
敬礼

{dept}
"""
        return template


# 全局实例
_llm_helper: Optional[LLMHelper] = None


def get_llm_helper() -> LLMHelper:
    """获取全局 LLMHelper 实例"""
    global _llm_helper
    if _llm_helper is None:
        _llm_helper = LLMHelper()
    return _llm_helper