"""Tests for output_formatter module."""

import pytest
from pathlib import Path
from src.graph_builder import GraphBuilder, NodeType, EdgeType
from src.attribution_engine import AttributionEngine
from src.output_formatter import (
    format_dot, write_dot_file,
    format_attribution_csv, write_csv_file,
    format_appeal_draft_txt, write_txt_file,
    export_all
)
from src.models import RejectionRecord, HisDetail, InsuranceItem, MedicalRecord


class TestOutputFormatter:
    """OutputFormatter 测试类"""

    def setup_method(self):
        """每个测试前创建新的 GraphBuilder 和 AttributionEngine"""
        self.graph_builder = GraphBuilder()
        self.engine = AttributionEngine(self.graph_builder)
        self._add_sample_data()

    def _add_sample_data(self):
        """添加示例数据用于测试"""
        rejection = RejectionRecord(
            patient_id="P001",
            settlement_date="2024-01-15",
            rejected_amount=500.0,
            rejection_code="RC001",
            dept="内科",
            doctor_id="D001"
        )
        self.graph_builder.add_rejection_node(rejection)

        his_detail = HisDetail(
            patient_id="P001",
            item_code="H001",
            item_name="检查费",
            price=100.0,
            quantity=5,
            dept="内科",
            billing_date="2024-01-15"
        )
        self.graph_builder.add_his_detail_node(his_detail)

        insurance_item = InsuranceItem(
            his_item_code="H001",
            insurance_item_code="I001",
            item_name="检查费",
            category="检查"
        )
        self.graph_builder.add_insurance_item_node(insurance_item)

        medical_record = MedicalRecord(
            patient_id="P001",
            main_diagnosis="肺炎",
            surgery_code="",
            admission_date="2024-01-10"
        )
        self.graph_builder.add_medical_record_node(medical_record)

        self.graph_builder.add_edges_from_rejection(
            rejection=rejection,
            his_details=[his_detail],
            insurance_items=[insurance_item],
            records=[medical_record]
        )

    def test_format_dot(self):
        """测试 DOT 格式生成"""
        dot_content = format_dot(self.engine, self.graph_builder)
        assert isinstance(dot_content, str)
        assert 'digraph' in dot_content
        assert 'REJECTION' in dot_content
        assert '内科' in dot_content

    def test_write_dot_file(self, tmp_path):
        """测试 DOT 文件写入"""
        dot_content = format_dot(self.engine, self.graph_builder)
        dot_path = tmp_path / 'test.dot'
        write_dot_file(dot_content, str(dot_path))
        assert dot_path.exists()
        content = dot_path.read_text(encoding='utf-8')
        assert 'digraph' in content

    def test_format_attribution_csv(self):
        """测试 CSV 格式生成"""
        csv_content = format_attribution_csv(self.engine)
        assert isinstance(csv_content, str)
        assert '科室' in csv_content
        assert '拒付金额' in csv_content
        assert '内科' in csv_content

    def test_write_csv_file(self, tmp_path):
        """测试 CSV 文件写入"""
        csv_content = format_attribution_csv(self.engine)
        csv_path = tmp_path / 'test.csv'
        write_csv_file(csv_content, str(csv_path))
        assert csv_path.exists()
        content = csv_path.read_text(encoding='utf-8')
        assert '科室' in content

    def test_format_appeal_draft_txt(self):
        """测试 TXT 格式生成"""
        txt_content = format_appeal_draft_txt(self.engine)
        assert isinstance(txt_content, str)
        assert '申诉材料草稿' in txt_content
        assert '内科' in txt_content

    def test_write_txt_file(self, tmp_path):
        """测试 TXT 文件写入"""
        txt_content = format_appeal_draft_txt(self.engine)
        txt_path = tmp_path / 'test.txt'
        write_txt_file(txt_content, str(txt_path))
        assert txt_path.exists()
        content = txt_path.read_text(encoding='utf-8')
        assert '申诉材料草稿' in content

    def test_export_all(self, tmp_path):
        """测试导出所有格式"""
        outputs = export_all(self.engine, self.graph_builder, str(tmp_path))
        assert isinstance(outputs, dict)
        assert 'dot' in outputs
        assert 'csv' in outputs
        assert 'txt' in outputs
        assert Path(outputs['dot']).exists()
        assert Path(outputs['csv']).exists()
        assert Path(outputs['txt']).exists()