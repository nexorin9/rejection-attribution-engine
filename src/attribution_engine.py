"""Attribution engine for BFS path finding and department attribution."""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict

import networkx as nx

from .graph_builder import GraphBuilder, NodeType, EdgeType


@dataclass
class AttributionPath:
    """归因路径数据类"""
    rejection_node_id: str
    path: List[str]  # 节点ID列表
    path_edges: List[Tuple[str, str]]  # 边列表
    dept_amounts: Dict[str, float]  # 科室 -> 金额
    reason_category: str


@dataclass
class DeptAttribution:
    """科室归因结果"""
    dept: str
    total_amount: float
    rejection_count: int
    reason_category: str
    paths: List[AttributionPath]


class AttributionEngine:
    """归因引擎：通过 BFS 遍历归因边，给定拒付记录输出完整归因路径"""

    def __init__(self, graph_builder: GraphBuilder):
        self.graph_builder = graph_builder
        self.graph = graph_builder.graph

    def find_attribution_path(self, rejection_node_id: str) -> Optional[List[str]]:
        """使用 BFS 遍历归因边，给定拒付节点输出完整归因路径

        遍历策略：
        - 从 REJECTION 节点出发
        - 沿 CAUSED_BY 边找到关联的 HIS_ITEM
        - 沿 BILLING 边找到关联的 DEPT
        - 沿 MAPPED_TO 边找到关联的 INSURANCE_ITEM
        - 沿 PERFORMED_BY 边找到关联的 DOCTOR
        """
        if rejection_node_id not in self.graph:
            return None

        path = [rejection_node_id]
        visited = {rejection_node_id}

        # BFS 遍历
        queue = [rejection_node_id]
        while queue:
            current = queue.pop(0)
            for successor in self.graph.successors(current):
                if successor not in visited:
                    visited.add(successor)
                    path.append(successor)
                    queue.append(successor)

        return path

    def extract_dept_responsibility(self, path: List[str]) -> Dict[str, float]:
        """从路径中提取科室归因金额

        规则：
        - 遍历路径中的边
        - 统计 ATTRIBUTED_TO 和 BILLING 边上的金额
        - 按科室聚合
        """
        dept_amounts = defaultdict(float)

        for i, node_id in enumerate(path):
            node_attrs = self.graph.nodes[node_id]
            if node_attrs.get('node_type') == NodeType.DEPT.value:
                # 查找该科室节点的所有入边（金额）
                for predecessor in self.graph.predecessors(node_id):
                    edge_data = self.graph.edges[predecessor, node_id]
                    weight = edge_data.get('weight', 0)
                    if weight > 0:
                        dept_amounts[node_attrs.get('dept', 'UNKNOWN')] += weight

        return dict(dept_amounts)

    def aggregate_dept_attributions(self) -> List[DeptAttribution]:
        """聚合所有拒付记录的科室归因

        返回：
            按拒付金额降序排列的科室归因列表
        """
        # 获取所有 REJECTION 节点的 node_id
        rejection_node_ids = [
            node_id for node_id in self.graph.nodes
            if self.graph.nodes[node_id].get('node_type') == NodeType.REJECTION.value
        ]

        # 按科室聚合
        dept_aggregated = defaultdict(lambda: {
            'total_amount': 0.0,
            'rejection_count': 0,
            'reason_category': 'UNKNOWN',
            'paths': []
        })

        for rejection_node_id in rejection_node_ids:
            rejection_attrs = self.graph.nodes[rejection_node_id]

            # 获取归因路径
            path = self.find_attribution_path(rejection_node_id)
            if not path:
                continue

            # 提取科室归因
            dept_amounts = self.extract_dept_responsibility(path)

            # 统计原因分类
            rejection_code = rejection_attrs.get('rejection_code', 'UNKNOWN')

            # 分配到各科室
            for dept, amount in dept_amounts.items():
                dept_aggregated[dept]['total_amount'] += amount
                dept_aggregated[dept]['rejection_count'] += 1
                dept_aggregated[dept]['reason_category'] = rejection_code

                # 记录路径
                attribution_path = AttributionPath(
                    rejection_node_id=rejection_node_id,
                    path=path,
                    path_edges=[],
                    dept_amounts={dept: amount},
                    reason_category=rejection_code
                )
                dept_aggregated[dept]['paths'].append(attribution_path)

        # 转换为 DeptAttribution 列表并按金额降序排序
        result = [
            DeptAttribution(
                dept=dept,
                total_amount=data['total_amount'],
                rejection_count=data['rejection_count'],
                reason_category=data['reason_category'],
                paths=data['paths']
            )
            for dept, data in dept_aggregated.items()
        ]

        result.sort(key=lambda x: x.total_amount, reverse=True)
        return result

    def get_attribution_result_dict(self) -> Dict:
        """获取归因结果字典格式（用于输出）"""
        dept_attributions = self.aggregate_dept_attributions()

        return {
            'total_depts': len(dept_attributions),
            'total_amount': sum(d.total_amount for d in dept_attributions),
            'departments': [
                {
                    'dept': d.dept,
                    'total_amount': d.total_amount,
                    'rejection_count': d.rejection_count,
                    'reason_category': d.reason_category
                }
                for d in dept_attributions
            ]
        }