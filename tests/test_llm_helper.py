"""Tests for llm_helper module."""

import pytest
from src.llm_helper import LLMHelper, get_llm_helper


class TestLLMHelper:
    """LLMHelper 测试类"""

    def setup_method(self):
        """每个测试前创建新的 LLMHelper 实例"""
        self.helper = LLMHelper()

    def test_load_api_key_no_key(self):
        """测试无 API key 时的处理"""
        # 不设置 OPENAI_API_KEY 环境变量
        helper = LLMHelper()
        key = helper.load_api_key()
        # key 可能为 None 或空字符串
        assert key is None or key == ''

    def test_has_api_key_false(self):
        """测试无 API key 时 has_api_key 返回 False"""
        helper = LLMHelper()
        assert helper.has_api_key() is False

    def test_generate_appeal_prompt(self):
        """测试申诉文案提示生成"""
        prompt = self.helper.generate_appeal_prompt(
            dept='内科',
            amount=500.0,
            reason_category='RC001',
            rejection_count=3
        )
        assert isinstance(prompt, str)
        assert '内科' in prompt
        assert '500' in prompt
        assert '检查项目不在医保目录内' in prompt  # RC001 maps to this description

    def test_generate_appeal_prompt_different_reasons(self):
        """测试不同原因分类的提示生成"""
        for reason_code in ['RC001', 'RC002', 'RC003', 'UNKNOWN']:
            prompt = self.helper.generate_appeal_prompt(
                dept='外科',
                amount=1000.0,
                reason_category=reason_code
            )
            assert isinstance(prompt, str)
            assert '外科' in prompt

    def test_call_llm_no_key(self):
        """测试无 API key 时 call_llm 返回 None"""
        result = self.helper.call_llm('test prompt')
        assert result is None

    def test_generate_with_fallback_no_key(self):
        """测试无 API key 时 generate_with_fallback 使用模板"""
        result = self.helper.generate_with_fallback(
            dept='内科',
            amount=500.0,
            reason_category='RC001'
        )
        assert isinstance(result, str)
        assert '内科' in result
        assert '500' in result

    def test_generate_with_fallback_all_reason_codes(self):
        """测试所有原因分类的降级生成"""
        for reason_code in ['RC001', 'RC002', 'RC003', 'UNKNOWN']:
            result = self.helper.generate_with_fallback(
                dept='儿科',
                amount=800.0,
                reason_category=reason_code
            )
            assert isinstance(result, str)
            assert '儿科' in result

    def test_get_llm_helper_singleton(self):
        """测试全局单例获取"""
        h1 = get_llm_helper()
        h2 = get_llm_helper()
        # 应该是同一个实例
        assert h1 is h2