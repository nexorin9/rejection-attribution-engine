"""Unit tests for graph_builder module."""

from datetime import date

import pytest

from src.graph_builder import (
    EdgeType,
    GraphBuilder,
    NodeType,
)
from src.models import HisDetail, InsuranceItem, MedicalRecord, RejectionRecord


class TestNodeCreation:
    """测试节点创建"""

    def test_add_rejection_node(self):
        builder = GraphBuilder()
        record = RejectionRecord(
            patient_id="P001",
            settlement_date=date(2025, 1, 15),
            rejected_amount=500.0,
            rejection_code="R01",
            dept="内科",
            doctor_id="D001"
        )
        node_id = builder.add_rejection_node(record)

        assert node_id == "REJECTION:P001"
        assert builder.node_count == 1
        node_data = builder.get_node_by_id(node_id)
        assert node_data['node_type'] == "REJECTION"
        assert node_data['patient_id'] == "P001"
        assert node_data['rejected_amount'] == 500.0
        assert node_data['rejection_code'] == "R01"
        assert node_data['dept'] == "内科"

    def test_add_his_detail_node(self):
        builder = GraphBuilder()
        detail = HisDetail(
            patient_id="P001",
            item_code="C001",
            item_name="检查项目",
            price=100.0,
            quantity=2.0,
            dept="检验科",
            billing_date=date(2025, 1, 10)
        )
        node_id = builder.add_his_detail_node(detail)

        assert node_id == "HIS_ITEM:P001:C001"
        assert builder.node_count == 1
        node_data = builder.get_node_by_id(node_id)
        assert node_data['node_type'] == "HIS_ITEM"
        assert node_data['item_code'] == "C001"
        assert node_data['price'] == 100.0

    def test_add_insurance_item_node(self):
        builder = GraphBuilder()
        item = InsuranceItem(
            his_item_code="C001",
            insurance_item_code="I001",
            item_name="医保检查项目",
            category="检验类"
        )
        node_id = builder.add_insurance_item_node(item)

        assert node_id == "INSURANCE_ITEM:I001"
        assert builder.node_count == 1
        node_data = builder.get_node_by_id(node_id)
        assert node_data['node_type'] == "INSURANCE_ITEM"
        assert node_data['insurance_item_code'] == "I001"

    def test_add_medical_record_node(self):
        builder = GraphBuilder()
        record = MedicalRecord(
            patient_id="P001",
            main_diagnosis="肺炎",
            surgery_code="S001",
            admission_date=date(2025, 1, 5)
        )
        node_id = builder.add_medical_record_node(record)

        assert node_id == "DIAGNOSIS:P001"
        assert builder.node_count == 1
        node_data = builder.get_node_by_id(node_id)
        assert node_data['node_type'] == "DIAGNOSIS"
        assert node_data['main_diagnosis'] == "肺炎"

    def test_add_dept_node(self):
        builder = GraphBuilder()
        node_id = builder.add_dept_node("内科")

        assert node_id == "DEPT:内科"
        assert builder.node_count == 1
        # 添加相同科室不会重复创建
        builder.add_dept_node("内科")
        assert builder.node_count == 1

    def test_add_doctor_node(self):
        builder = GraphBuilder()
        node_id = builder.add_doctor_node("D001")

        assert node_id == "DOCTOR:D001"
        assert builder.node_count == 1


class TestEdgeCreation:
    """测试边创建"""

    def test_add_edges_from_rejection(self):
        builder = GraphBuilder()

        rejection = RejectionRecord(
            patient_id="P001",
            settlement_date=date(2025, 1, 15),
            rejected_amount=500.0,
            rejection_code="R01",
            dept="内科",
            doctor_id="D001"
        )

        his_details = [
            HisDetail(
                patient_id="P001",
                item_code="C001",
                item_name="检查项目",
                price=100.0,
                quantity=2.0,
                dept="检验科",
                billing_date=date(2025, 1, 10)
            )
        ]

        insurance_items = [
            InsuranceItem(
                his_item_code="C001",
                insurance_item_code="I001",
                item_name="医保检查项目",
                category="检验类"
            )
        ]

        records = []

        added = builder.add_edges_from_rejection(rejection, his_details, insurance_items, records)

        # 验证节点数量：拒付、HIS项目、医保项目、内科、检验科、医生
        assert builder.node_count >= 5

        # 验证边已添加
        assert len(added) > 0

        # 验证边类型
        caused_by_edges = builder.get_edges_by_type(EdgeType.CAUSED_BY)
        assert len(caused_by_edges) >= 1

        attribution_edges = builder.get_edges_by_type(EdgeType.ATTRIBUTED_TO)
        assert len(attribution_edges) >= 1

        billing_edges = builder.get_edges_by_type(EdgeType.BILLING)
        assert len(billing_edges) >= 1


class TestQueryMethods:
    """测试查询方法"""

    def test_get_nodes_by_type(self):
        builder = GraphBuilder()

        # 添加多个节点
        builder.add_rejection_node(RejectionRecord(
            patient_id="P001",
            settlement_date=date(2025, 1, 15),
            rejected_amount=500.0,
            rejection_code="R01",
            dept="内科",
            doctor_id="D001"
        ))
        builder.add_rejection_node(RejectionRecord(
            patient_id="P002",
            settlement_date=date(2025, 1, 16),
            rejected_amount=300.0,
            rejection_code="R02",
            dept="外科",
            doctor_id="D002"
        ))

        rejections = builder.get_nodes_by_type(NodeType.REJECTION)
        assert len(rejections) == 2

        his_items = builder.get_nodes_by_type(NodeType.HIS_ITEM)
        assert len(his_items) == 0

    def test_get_edges_by_type(self):
        builder = GraphBuilder()

        rejection = RejectionRecord(
            patient_id="P001",
            settlement_date=date(2025, 1, 15),
            rejected_amount=500.0,
            rejection_code="R01",
            dept="内科",
            doctor_id=None
        )

        his_details = [
            HisDetail(
                patient_id="P001",
                item_code="C001",
                item_name="检查项目",
                price=100.0,
                quantity=2.0,
                dept="内科",
                billing_date=date(2025, 1, 10)
            )
        ]

        builder.add_edges_from_rejection(rejection, his_details, [], [])

        caused_by = builder.get_edges_by_type(EdgeType.CAUSED_BY)
        assert len(caused_by) >= 1


class TestValidation:
    """测试图结构验证"""

    def test_validate_graph_completeness_empty(self):
        builder = GraphBuilder()
        results = builder.validate_graph_completeness()

        assert results['has_rejections'] is False
        assert results['has_his_items'] is False
        assert results['has_depts'] is False
        assert results['has_causation_edges'] is False
        assert results['has_attribution_edges'] is False

    def test_validate_graph_completeness_with_data(self):
        builder = GraphBuilder()

        rejection = RejectionRecord(
            patient_id="P001",
            settlement_date=date(2025, 1, 15),
            rejected_amount=500.0,
            rejection_code="R01",
            dept="内科",
            doctor_id=None
        )

        his_details = [
            HisDetail(
                patient_id="P001",
                item_code="C001",
                item_name="检查项目",
                price=100.0,
                quantity=2.0,
                dept="内科",
                billing_date=date(2025, 1, 10)
            )
        ]

        builder.add_edges_from_rejection(rejection, his_details, [], [])
        results = builder.validate_graph_completeness()

        assert results['has_rejections'] is True
        assert results['has_his_items'] is True
        assert results['has_depts'] is True
        assert results['has_causation_edges'] is True
        assert results['has_attribution_edges'] is True
