"""Configuration module for rejection attribution engine.

集中管理：
- 路径配置
- 字段映射配置
- 归因规则配置
"""

from pathlib import Path
from typing import Dict, List


# 默认数据目录
DEFAULT_DATA_DIR = Path(__file__).parent.parent / 'data'

# 字段映射配置（His项目编码 → 医保诊疗编码）
FIELD_MAPPING: Dict[str, str] = {
    'his_item_code': 'insurance_item_code',
    'item_name': 'item_name',
    'price': 'price',
    'quantity': 'quantity'
}

# 拒付原因代码 → 分类映射
REJECTION_CODE_CATEGORY: Dict[str, str] = {
    'RC001': '检查项目不在医保目录内',
    'RC002': '费用明细与医嘱不一致',
    'RC003': '超出医保支付范围',
    'RC004': '材料费超限',
    'RC005': '违反限定支付条件',
    'RC999': '其他'
}

# 原因分类列表
REASON_CATEGORIES = list(REJECTION_CODE_CATEGORY.values())

# 节点类型
NODE_TYPES = [
    'REJECTION',
    'HIS_ITEM',
    'INSURANCE_ITEM',
    'DEPT',
    'DOCTOR',
    'DIAGNOSIS'
]

# 边类型
EDGE_TYPES = [
    'CAUSED_BY',
    'BILLING',
    'MAPPED_TO',
    'ATTRIBUTED_TO',
    'PERFORMED_BY'
]

# 输出格式
OUTPUT_FORMATS = ['dot', 'csv', 'txt', 'all']

# 图可视化配置
GRAPHVIZ_CONFIG = {
    'rankdir': 'LR',
    'fontname': 'SimHei',
    'node_style': 'filled',
    'edge_style': ''
}

# 节点颜色配置
NODE_COLORS = {
    'REJECTION': '#FF6B6B',
    'HIS_ITEM': '#4ECDC4',
    'INSURANCE_ITEM': '#45B7D1',
    'DEPT': '#96CEB4',
    'DOCTOR': '#FFEAA7',
    'DIAGNOSIS': '#DDA0DD'
}

# 节点形状配置
NODE_SHAPES = {
    'REJECTION': 'box',
    'HIS_ITEM': 'ellipse',
    'INSURANCE_ITEM': 'diamond',
    'DEPT': 'doubleoctagon',
    'DOCTOR': 'circle',
    'DIAGNOSIS': 'parallelogram'
}


def get_config() -> Dict:
    """获取完整配置字典"""
    return {
        'default_data_dir': str(DEFAULT_DATA_DIR),
        'field_mapping': FIELD_MAPPING,
        'rejection_code_category': REJECTION_CODE_CATEGORY,
        'reason_categories': REASON_CATEGORIES,
        'node_types': NODE_TYPES,
        'edge_types': EDGE_TYPES,
        'output_formats': OUTPUT_FORMATS,
        'graphviz_config': GRAPHVIZ_CONFIG,
        'node_colors': NODE_COLORS,
        'node_shapes': NODE_SHAPES
    }


def get_rejection_category(code: str) -> str:
    """获取拒付原因分类

    参数：
        code: 拒付原因代码

    返回：
        分类描述字符串
    """
    return REJECTION_CODE_CATEGORY.get(code, REJECTION_CODE_CATEGORY.get('RC999', '其他'))


def validate_rejection_code(code: str) -> bool:
    """验证拒付代码是否合法

    参数：
        code: 拒付原因代码

    返回：
        是否合法
    """
    return code in REJECTION_CODE_CATEGORY