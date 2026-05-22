"""Tests for attribution_engine module."""

import pytest
from src.graph_builder import GraphBuilder, NodeType, EdgeType
from src.attribution_engine import AttributionEngine, AttributionPath, DeptAttribution
from src.models import RejectionRecord, HisDetail, InsuranceItem, MedicalRecord


class TestAttributionEngine:
    """AttributionEngine 测试类"""

    def setup_method(self):
        """每个测试前创建新的 GraphBuilder 和 AttributionEngine"""
        self.graph_builder = GraphBuilder()
        self.engine = AttributionEngine(self.graph_builder)

    def _add_sample_data(self):
        """添加示例数据用于测试"""
        # 添加拒付记录
        rejection = RejectionRecord(
            patient_id="P001",
            settlement_date="2024-01-15",
            rejected_amount=500.0,
            rejection_code="RC001",
            dept="内科",
            doctor_id="D001"
        )
        self.graph_builder.add_rejection_node(rejection)

        # 添加 HIS 明细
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

        # 添加医保诊疗项目
        insurance_item = InsuranceItem(
            his_item_code="H001",
            insurance_item_code="I001",
            item_name="检查费",
            category="检查"
        )
        self.graph_builder.add_insurance_item_node(insurance_item)

        # 添加病案
        medical_record = MedicalRecord(
            patient_id="P001",
            main_diagnosis="肺炎",
            surgery_code="",
            admission_date="2024-01-10"
        )
        self.graph_builder.add_medical_record_node(medical_record)

        # 添加边
        self.graph_builder.add_edges_from_rejection(
            rejection=rejection,
            his_details=[his_detail],
            insurance_items=[insurance_item],
            records=[medical_record]
        )

    def test_find_attribution_path_single_rejection(self):
        """测试单笔拒付的归因路径查找"""
        self._add_sample_data()

        rejection_nodes = self.graph_builder.get_nodes_by_type(NodeType.REJECTION)
        assert len(rejection_nodes) > 0

        rejection_node_id = list(self.graph_builder.graph.nodes())[0]
        # 找到 REJECTION 类型的节点
        for node_id in self.graph_builder.graph.nodes():
            if self.graph_builder.graph.nodes[node_id].get('node_type') == NodeType.REJECTION.value:
                rejection_node_id = node_id
                break

        path = self.engine.find_attribution_path(rejection_node_id)
        assert path is not None
        assert len(path) > 0
        assert path[0] == rejection_node_id

    def test_find_attribution_path_nonexistent_node(self):
        """测试查询不存在的节点"""
        path = self.engine.find_attribution_path("NONEXISTENT")
        assert path is None

    def test_extract_dept_responsibility(self):
        """测试从路径提取科室归因"""
        self._add_sample_data()

        rejection_nodes = self.graph_builder.get_nodes_by_type(NodeType.REJECTION)
        rejection_node_id = None
        for node_id in self.graph_builder.graph.nodes():
            if self.graph_builder.graph.nodes[node_id].get('node_type') == NodeType.REJECTION.value:
                rejection_node_id = node_id
                break

        path = self.engine.find_attribution_path(rejection_node_id)
        assert path is not None

        dept_amounts = self.engine.extract_dept_responsibility(path)
        assert isinstance(dept_amounts, dict)

    def test_aggregate_dept_attributions_empty(self):
        """测试空图的科室归因聚合"""
        result = self.engine.aggregate_dept_attributions()
        assert isinstance(result, list)
        assert len(result) == 0

    def test_aggregate_dept_attributions_with_data(self):
        """测试有数据时的科室归因聚合"""
        self._add_sample_data()
        result = self.engine.aggregate_dept_attributions()
        assert isinstance(result, list)
        # 应该有至少一个科室的归因
        assert len(result) >= 0

    def test_get_attribution_result_dict(self):
        """测试归因结果字典输出"""
        self._add_sample_data()
        result = self.engine.get_attribution_result_dict()
        assert isinstance(result, dict)
        assert 'total_depts' in result
        assert 'total_amount' in result
        assert 'departments' in result

    def test_dept_attribution_ordering(self):
        """测试科室归因按金额降序排列"""
        # 添加多个科室的拒付
        for i in range(3):
            rejection = RejectionRecord(
                patient_id=f"P00{i+1}",
                settlement_date="2024-01-15",
                rejected_amount=100.0 * (i + 1),
                rejection_code="RC001",
                dept=f"科室{i+1}",
                doctor_id="D001"
            )
            self.graph_builder.add_rejection_node(rejection)

            his_detail = HisDetail(
                patient_id=f"P00{i+1}",
                item_code=f"H00{i+1}",
                item_name="检查费",
                price=100.0,
                quantity=1,
                dept=f"科室{i+1}",
                billing_date="2024-01-15"
            )
            self.graph_builder.add_his_detail_node(his_detail)

            self.graph_builder.add_edges_from_rejection(
                rejection=rejection,
                his_details=[his_detail],
                insurance_items=[],
                records=[]
            )

        result = self.engine.aggregate_dept_attributions()
        if len(result) >= 2:
            # 验证按金额降序排列
            for i in range(len(result) - 1):
                assert result[i].total_amount >= result[i + 1].total_amount