"""NetworkX graph builder for rejection attribution."""

from enum import Enum
from typing import Dict, List, Optional, Set

import networkx as nx

from .models import RejectionRecord, HisDetail, InsuranceItem, MedicalRecord


class NodeType(str, Enum):
    """图节点类型枚举"""
    REJECTION = "REJECTION"
    HIS_ITEM = "HIS_ITEM"
    INSURANCE_ITEM = "INSURANCE_ITEM"
    DEPT = "DEPT"
    DOCTOR = "DOCTOR"
    DIAGNOSIS = "DIAGNOSIS"


class EdgeType(str, Enum):
    """图边类型枚举"""
    CAUSED_BY = "CAUSED_BY"
    BILLING = "BILLING"
    MAPPED_TO = "MAPPED_TO"
    ATTRIBUTED_TO = "ATTRIBUTED_TO"
    PERFORMED_BY = "PERFORMED_BY"


class GraphBuilder:
    """异构图构建器：拒付记录→HIS明细→医保诊疗项目→科室/医生"""

    def __init__(self):
        self.graph: nx.DiGraph = nx.DiGraph()
        self._node_ids: Dict[tuple, str] = {}  # (node_type, identifier) -> node_id

    def _make_node_id(self, node_type: NodeType, identifier: str) -> str:
        """生成唯一节点ID"""
        key = (node_type.value, identifier)
        if key not in self._node_ids:
            self._node_ids[key] = f"{node_type.value}:{identifier}"
        return self._node_ids[key]

    def add_rejection_node(self, record: RejectionRecord) -> str:
        """添加拒付记录节点"""
        node_id = self._make_node_id(NodeType.REJECTION, record.patient_id)
        self.graph.add_node(
            node_id,
            node_type=NodeType.REJECTION.value,
            patient_id=record.patient_id,
            settlement_date=str(record.settlement_date),
            rejected_amount=record.rejected_amount,
            rejection_code=record.rejection_code,
            dept=record.dept,
            doctor_id=record.doctor_id
        )
        return node_id

    def add_his_detail_node(self, detail: HisDetail) -> str:
        """添加HIS计费明细节点"""
        node_id = self._make_node_id(NodeType.HIS_ITEM, f"{detail.patient_id}:{detail.item_code}")
        self.graph.add_node(
            node_id,
            node_type=NodeType.HIS_ITEM.value,
            patient_id=detail.patient_id,
            item_code=detail.item_code,
            item_name=detail.item_name,
            price=detail.price,
            quantity=detail.quantity,
            dept=detail.dept,
            billing_date=str(detail.billing_date)
        )
        return node_id

    def add_insurance_item_node(self, item: InsuranceItem) -> str:
        """添加医保诊疗项目节点"""
        node_id = self._make_node_id(NodeType.INSURANCE_ITEM, item.insurance_item_code)
        self.graph.add_node(
            node_id,
            node_type=NodeType.INSURANCE_ITEM.value,
            his_item_code=item.his_item_code,
            insurance_item_code=item.insurance_item_code,
            item_name=item.item_name,
            category=item.category
        )
        return node_id

    def add_medical_record_node(self, record: MedicalRecord) -> str:
        """添加病案首页节点"""
        node_id = self._make_node_id(NodeType.DIAGNOSIS, record.patient_id)
        self.graph.add_node(
            node_id,
            node_type=NodeType.DIAGNOSIS.value,
            patient_id=record.patient_id,
            main_diagnosis=record.main_diagnosis,
            surgery_code=record.surgery_code,
            admission_date=str(record.admission_date)
        )
        return node_id

    def add_dept_node(self, dept_name: str) -> str:
        """添加科室节点"""
        node_id = self._make_node_id(NodeType.DEPT, dept_name)
        if node_id not in self.graph:
            self.graph.add_node(
                node_id,
                node_type=NodeType.DEPT.value,
                dept=dept_name
            )
        return node_id

    def add_doctor_node(self, doctor_id: str) -> str:
        """添加医生节点"""
        node_id = self._make_node_id(NodeType.DOCTOR, doctor_id)
        if node_id not in self.graph:
            self.graph.add_node(
                node_id,
                node_type=NodeType.DOCTOR.value,
                doctor_id=doctor_id
            )
        return node_id

    def add_edges_from_rejection(
        self,
        rejection: RejectionRecord,
        his_details: List[HisDetail],
        insurance_items: List[InsuranceItem],
        records: List[MedicalRecord]
    ) -> List[str]:
        """从拒付记录出发，添加完整的归因边

        边关系：
        - REJECTION -CAUSED_BY-> HIS_ITEM (该拒付由哪些计费明细引起)
        - HIS_ITEM -BILLING-> DEPT (计费明细归属科室)
        - HIS_ITEM -MAPPED_TO-> INSURANCE_ITEM (HIS项目映射到医保项目)
        - REJECTION -ATTRIBUTED_TO-> DEPT (拒付直接归因到科室)
        - HIS_ITEM -PERFORMED_BY-> DOCTOR (计费明细由某医生执行)
        - DEPT -ATTRIBUTED_TO-> DEPT (科室之间的传导归因)
        """
        added_edges = []

        # 首先添加拒付节点
        rejection_node = self.add_rejection_node(rejection)

        # 确保科室和医生节点存在
        dept_node = self.add_dept_node(rejection.dept)
        if rejection.doctor_id:
            doctor_node = self.add_doctor_node(rejection.doctor_id)

        # 拒付直接归因到科室
        edge_id = f"{rejection_node}->{dept_node}"
        if not self.graph.has_edge(rejection_node, dept_node):
            self.graph.add_edge(
                rejection_node, dept_node,
                edge_type=EdgeType.ATTRIBUTED_TO.value,
                weight=rejection.rejected_amount
            )
            added_edges.append(edge_id)

        # 关联HIS明细
        for detail in his_details:
            his_node = self.add_his_detail_node(detail)

            # 拒付由HIS明细引起
            edge_id = f"{rejection_node}->{his_node}"
            if not self.graph.has_edge(rejection_node, his_node):
                self.graph.add_edge(
                    rejection_node, his_node,
                    edge_type=EdgeType.CAUSED_BY.value,
                    weight=detail.price * detail.quantity
                )
                added_edges.append(edge_id)

            # HIS明细归属科室
            detail_dept_node = self.add_dept_node(detail.dept)
            edge_id = f"{his_node}->{detail_dept_node}"
            if not self.graph.has_edge(his_node, detail_dept_node):
                self.graph.add_edge(
                    his_node, detail_dept_node,
                    edge_type=EdgeType.BILLING.value,
                    weight=detail.price * detail.quantity
                )
                added_edges.append(edge_id)

            # HIS项目映射到医保项目
            for ins_item in insurance_items:
                if ins_item.his_item_code == detail.item_code:
                    ins_node = self.add_insurance_item_node(ins_item)
                    edge_id = f"{his_node}->{ins_node}"
                    if not self.graph.has_edge(his_node, ins_node):
                        self.graph.add_edge(
                            his_node, ins_node,
                            edge_type=EdgeType.MAPPED_TO.value
                        )
                        added_edges.append(edge_id)

            # 计费明细由医生执行
            if rejection.doctor_id:
                edge_id = f"{his_node}->{doctor_node}"
                if not self.graph.has_edge(his_node, doctor_node):
                    self.graph.add_edge(
                        his_node, doctor_node,
                        edge_type=EdgeType.PERFORMED_BY.value
                    )
                    added_edges.append(edge_id)

        return added_edges

    def get_node_by_id(self, node_id: str) -> Optional[Dict]:
        """根据节点ID查询节点属性"""
        if node_id in self.graph:
            return self.graph.nodes[node_id]
        return None

    def get_nodes_by_type(self, node_type: NodeType) -> List[Dict]:
        """获取指定类型的所有节点"""
        return [
            self.graph.nodes[node_id]
            for node_id in self.graph.nodes
            if self.graph.nodes[node_id].get('node_type') == node_type.value
        ]

    def get_edges_by_type(self, edge_type: EdgeType) -> List[tuple]:
        """获取指定类型的所有边"""
        return [
            (u, v, data)
            for u, v, data in self.graph.edges(data=True)
            if data.get('edge_type') == edge_type.value
        ]

    def validate_graph_completeness(self) -> Dict[str, bool]:
        """检查图结构完整性"""
        results = {
            'has_rejections': len(self.get_nodes_by_type(NodeType.REJECTION)) > 0,
            'has_his_items': len(self.get_nodes_by_type(NodeType.HIS_ITEM)) > 0,
            'has_depts': len(self.get_nodes_by_type(NodeType.DEPT)) > 0,
            'has_causation_edges': len(self.get_edges_by_type(EdgeType.CAUSED_BY)) > 0,
            'has_attribution_edges': len(self.get_edges_by_type(EdgeType.ATTRIBUTED_TO)) > 0,
        }
        return results

    @property
    def node_count(self) -> int:
        return self.graph.number_of_nodes()

    @property
    def edge_count(self) -> int:
        return self.graph.number_of_edges()
