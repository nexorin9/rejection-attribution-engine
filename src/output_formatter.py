"""Output formatter for DOT, CSV, and TXT export."""

from typing import Dict, List
from pathlib import Path

from .attribution_engine import AttributionEngine, DeptAttribution
from .graph_builder import GraphBuilder, NodeType, EdgeType


# 节点颜色映射
NODE_COLORS = {
    NodeType.REJECTION.value: '#FF6B6B',       # 红色 - 拒付节点
    NodeType.HIS_ITEM.value: '#4ECDC4',        # 青色 - HIS计费项目
    NodeType.INSURANCE_ITEM.value: '#45B7D1', # 蓝色 - 医保诊疗项目
    NodeType.DEPT.value: '#96CEB4',            # 绿色 - 科室
    NodeType.DOCTOR.value: '#FFEAA7',          # 黄色 - 医生
    NodeType.DIAGNOSIS.value: '#DDA0DD',       # 紫色 - 诊断
}

# 节点形状映射
NODE_SHAPES = {
    NodeType.REJECTION.value: 'box',
    NodeType.HIS_ITEM.value: 'ellipse',
    NodeType.INSURANCE_ITEM.value: 'diamond',
    NodeType.DEPT.value: 'doubleoctagon',
    NodeType.DOCTOR.value: 'circle',
    NodeType.DIAGNOSIS.value: 'parallelogram',
}


def format_dot(attribution_engine: AttributionEngine, graph_builder: GraphBuilder) -> str:
    """生成 DOT 格式归因路径图

    参数：
        attribution_engine: 归因引擎实例
        graph_builder: 图构建器实例

    返回：
        DOT 格式字符串
    """
    lines = [
        'digraph RejectionAttribution {',
        '    rankdir=LR;',
        '    node [fontname="SimHei"];',
        '    edge [fontname="SimHei"];',
        ''
    ]

    # 添加节点定义
    for node_id in graph_builder.graph.nodes():
        node_attrs = graph_builder.graph.nodes[node_id]
        node_type = node_attrs.get('node_type', 'UNKNOWN')
        color = NODE_COLORS.get(node_type, '#CCCCCC')
        shape = NODE_SHAPES.get(node_type, 'box')

        # 生成节点标签
        if node_type == NodeType.REJECTION.value:
            label = f"拒付\\n{node_attrs.get('patient_id', '')}\\n¥{node_attrs.get('rejected_amount', 0)}"
        elif node_type == NodeType.HIS_ITEM.value:
            label = f"{node_attrs.get('item_name', '')}\\n¥{node_attrs.get('price', 0)}×{node_attrs.get('quantity', 0)}"
        elif node_type == NodeType.INSURANCE_ITEM.value:
            label = f"{node_attrs.get('item_name', '')}\\n[{node_attrs.get('insurance_item_code', '')}]"
        elif node_type == NodeType.DEPT.value:
            label = f"科室:{node_attrs.get('dept', '')}"
        elif node_type == NodeType.DOCTOR.value:
            label = f"医生:{node_attrs.get('doctor_id', '')}"
        elif node_type == NodeType.DIAGNOSIS.value:
            label = f"诊断:{node_attrs.get('main_diagnosis', '')}"
        else:
            label = node_id

        lines.append(f'    "{node_id}" [label="{label}" shape={shape} style=filled fillcolor="{color}"];')

    lines.append('')

    # 添加边定义
    for u, v, data in graph_builder.graph.edges(data=True):
        edge_type = data.get('edge_type', '')
        weight = data.get('weight', 0)

        # 边标签
        edge_label = edge_type
        if weight > 0:
            edge_label += f" ¥{weight}"

        lines.append(f'    "{u}" -> "{v}" [label="{edge_label}"];')

    lines.append('}')
    return '\n'.join(lines)


def write_dot_file(dot_content: str, output_path: str) -> None:
    """写入 DOT 文件

    参数：
        dot_content: DOT 格式内容
        output_path: 输出文件路径
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(dot_content)


def format_attribution_csv(attribution_engine: AttributionEngine) -> str:
    """生成科室归因台账 CSV

    参数：
        attribution_engine: 归因引擎实例

    返回：
        CSV 格式字符串
    """
    dept_attributions = attribution_engine.aggregate_dept_attributions()

    lines = ['科室,拒付金额,原因分类,建议处理,拒付笔数']

    for dept_attr in dept_attributions:
        dept = dept_attr.dept
        total_amount = dept_attr.total_amount
        reason_category = dept_attr.reason_category
        rejection_count = dept_attr.rejection_count

        # 根据原因分类生成建议处理
        if 'RC001' in reason_category:
            suggestion = '请核对检查项目是否在医保目录内'
        elif 'RC002' in reason_category:
            suggestion = '请核对费用明细与医嘱是否一致'
        else:
            suggestion = '请核对相关政策规定'

        lines.append(f'{dept},{total_amount:.2f},{reason_category},{suggestion},{rejection_count}')

    return '\n'.join(lines)


def write_csv_file(csv_content: str, output_path: str) -> None:
    """写入 CSV 文件

    参数：
        csv_content: CSV 格式内容
        output_path: 输出文件路径
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(csv_content)


def format_appeal_draft_txt(attribution_engine: AttributionEngine) -> str:
    """生成申诉材料草稿 TXT（中性表述）

    参数：
        attribution_engine: 归因引擎实例

    返回：
        TXT 格式字符串
    """
    dept_attributions = attribution_engine.aggregate_dept_attributions()

    lines = [
        '=== 医保拒付归因申诉材料草稿 ===',
        '',
        '（本材料由系统辅助生成，仅供协办人员参考）',
        ''
    ]

    for i, dept_attr in enumerate(dept_attributions, 1):
        lines.append(f'【科室{i}】 {dept_attr.dept}')
        lines.append(f'  - 拒付总金额：¥{dept_attr.total_amount:.2f}')
        lines.append(f'  - 拒付笔数：{dept_attr.rejection_count} 笔')
        lines.append(f'  - 原因分类：{dept_attr.reason_category}')

        # 中性表述说明归因情况
        lines.append(f'  - 归因说明：本科室涉及上述拒付记录，建议核对检查项目与医保目录的对应关系。')

        # LLM 辅助预留接口提示
        if hasattr(attribution_engine, 'llm_helper') and attribution_engine.llm_helper:
            lines.append(f'  - 文案辅助：可调用 LLM 生成正式申诉文案')
        lines.append('')

    lines.append('---')
    lines.append('说明：本草稿为中性协办材料，不构成最终结论。')
    lines.append('生成时间：系统自动生成')

    return '\n'.join(lines)


def write_txt_file(txt_content: str, output_path: str) -> None:
    """写入 TXT 文件

    参数：
        txt_content: TXT 格式内容
        output_path: 输出文件路径
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(txt_content)


def export_all(attribution_engine: AttributionEngine, graph_builder: GraphBuilder, output_dir: str) -> Dict[str, str]:
    """导出所有格式的归因结果

    参数：
        attribution_engine: 归因引擎实例
        graph_builder: 图构建器实例
        output_dir: 输出目录

    返回：
        输出文件路径字典
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    outputs = {}

    # DOT 可视化图
    dot_content = format_dot(attribution_engine, graph_builder)
    dot_path = output_dir / 'attribution.dot'
    write_dot_file(dot_content, str(dot_path))
    outputs['dot'] = str(dot_path)

    # CSV 科室归因台账
    csv_content = format_attribution_csv(attribution_engine)
    csv_path = output_dir / 'dept_attribution.csv'
    write_csv_file(csv_content, str(csv_path))
    outputs['csv'] = str(csv_path)

    # TXT 申诉材料草稿
    txt_content = format_appeal_draft_txt(attribution_engine)
    txt_path = output_dir / 'appeal_draft.txt'
    write_txt_file(txt_content, str(txt_path))
    outputs['txt'] = str(txt_path)

    return outputs