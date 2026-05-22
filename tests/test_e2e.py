"""End-to-end tests for rejection attribution engine."""

import pytest
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.cli import run_pipeline
from src.graph_builder import GraphBuilder
from src.attribution_engine import AttributionEngine
from src.parser import load_all_data


class TestEndToEnd:
    """端到端测试类"""

    def test_full_pipeline(self):
        """测试完整流程：加载CSV → 图建模 → 归因 → 输出DOT/CSV/TXT"""
        # 运行 pipeline
        result = run_pipeline('data/', 'output/', 'all')

        # 验证输出文件
        assert 'dot' in result
        assert 'csv' in result
        assert 'txt' in result

        dot_path = Path(result['dot'])
        csv_path = Path(result['csv'])
        txt_path = Path(result['txt'])

        assert dot_path.exists(), f'DOT file not found: {dot_path}'
        assert csv_path.exists(), f'CSV file not found: {csv_path}'
        assert txt_path.exists(), f'TXT file not found: {txt_path}'

        # 验证 DOT 文件内容
        dot_content = dot_path.read_text(encoding='utf-8')
        assert 'digraph' in dot_content
        assert 'REJECTION' in dot_content
        assert '内科' in dot_content or 'DEPT' in dot_content

        # 验证 CSV 文件内容
        csv_content = csv_path.read_text(encoding='utf-8')
        assert '科室' in csv_content
        assert '拒付金额' in csv_content
        assert '内科' in csv_content or '外科' in csv_content or '儿科' in csv_content

        # 验证 TXT 文件内容
        txt_content = txt_path.read_text(encoding='utf-8')
        assert '申诉材料草稿' in txt_content
        assert '内科' in txt_content or '外科' in txt_content or '儿科' in txt_content

    def test_pipeline_csv_only(self):
        """测试仅导出 CSV 格式"""
        result = run_pipeline('data/', 'output_csv/', 'csv')

        assert 'csv' in result
        csv_path = Path(result['csv'])
        assert csv_path.exists()

    def test_pipeline_dot_only(self):
        """测试仅导出 DOT 格式"""
        result = run_pipeline('data/', 'output_dot/', 'dot')

        assert 'dot' in result
        dot_path = Path(result['dot'])
        assert dot_path.exists()

    def test_pipeline_txt_only(self):
        """测试仅导出 TXT 格式"""
        result = run_pipeline('data/', 'output_txt/', 'txt')

        assert 'txt' in result
        txt_path = Path(result['txt'])
        assert txt_path.exists()

    def test_loading_and_graph_building(self):
        """测试数据加载和图构建"""
        # 加载数据
        data = load_all_data(
            'data/rejection.csv',
            'data/his_detail.csv',
            'data/insurance_item.csv',
            'data/medical_record.csv'
        )

        assert len(data['rejections']) == 3
        assert len(data['his_details']) == 5
        assert len(data['insurance_items']) == 4
        assert len(data['medical_records']) == 3

        # 构建图
        graph_builder = GraphBuilder()

        for rejection in data['rejections']:
            related_his = [
                d for d in data['his_details']
                if d.patient_id == rejection.patient_id
            ]
            related_insurance = [
                item for item in data['insurance_items']
                if any(h.item_code == item.his_item_code for h in related_his)
            ]
            related_records = [
                r for r in data['medical_records']
                if r.patient_id == rejection.patient_id
            ]

            graph_builder.add_edges_from_rejection(
                rejection=rejection,
                his_details=related_his,
                insurance_items=related_insurance,
                records=related_records
            )

        # 验证图结构
        assert graph_builder.node_count > 0
        assert graph_builder.edge_count > 0

    def test_attribution_results(self):
        """测试归因结果结构"""
        data = load_all_data(
            'data/rejection.csv',
            'data/his_detail.csv',
            'data/insurance_item.csv',
            'data/medical_record.csv'
        )

        graph_builder = GraphBuilder()

        for rejection in data['rejections']:
            related_his = [
                d for d in data['his_details']
                if d.patient_id == rejection.patient_id
            ]
            related_insurance = [
                item for item in data['insurance_items']
                if any(h.item_code == item.his_item_code for h in related_his)
            ]
            related_records = [
                r for r in data['medical_records']
                if r.patient_id == rejection.patient_id
            ]

            graph_builder.add_edges_from_rejection(
                rejection=rejection,
                his_details=related_his,
                insurance_items=related_insurance,
                records=related_records
            )

        engine = AttributionEngine(graph_builder)
        result = engine.get_attribution_result_dict()

        assert 'total_depts' in result
        assert 'total_amount' in result
        assert 'departments' in result
        assert result['total_depts'] >= 0
        assert len(result['departments']) >= 0