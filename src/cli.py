"""CLI entry point for rejection attribution engine.

Usage:
    python -m src.cli load --input data/ --output output/
    python -m src.cli attribute --input output/
    python -m src.cli output --input output/ --format all
"""

import sys
from pathlib import Path
from typing import Optional

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.parser import load_all_data, ParserError
from src.graph_builder import GraphBuilder
from src.attribution_engine import AttributionEngine
from src.output_formatter import export_all
from src.llm_helper import get_llm_helper


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """医保拒付归因引擎 - 将拒付记录追溯到科室/医生，生成归因报告"""
    pass


@cli.command()
@click.option('--input', '-i', required=True, help='输入数据目录路径')
@click.option('--output', '-o', required=True, help='输出目录路径')
def load(input: str, output: str):
    """加载 CSV 数据文件，构建归因图

    期望在 input 目录中找到以下文件：
    - rejection.csv: 拒付清单
    - his_detail.csv: HIS计费明细
    - insurance_item.csv: 医保诊疗项目目录
    - medical_record.csv: 病案首页
    """
    click.echo(f'开始加载数据: {input}')

    input_path = Path(input)
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)

    # 查找数据文件
    files = {
        'rejection': input_path / 'rejection.csv',
        'his': input_path / 'his_detail.csv',
        'insurance': input_path / 'insurance_item.csv',
        'medical_record': input_path / 'medical_record.csv'
    }

    # 检查文件是否存在
    missing = [name for name, path in files.items() if not path.exists()]
    if missing:
        click.echo(f'错误: 缺少以下文件: {", ".join(missing)}', err=True)
        sys.exit(1)

    try:
        # 加载数据
        data = load_all_data(
            str(files['rejection']),
            str(files['his']),
            str(files['insurance']),
            str(files['medical_record'])
        )

        click.echo(f'成功加载 {len(data["rejections"])} 条拒付记录')
        click.echo(f'成功加载 {len(data["his_details"])} 条HIS明细')
        click.echo(f'成功加载 {len(data["insurance_items"])} 条医保项目')
        click.echo(f'成功加载 {len(data["medical_records"])} 条病案记录')

        # 构建图
        graph_builder = GraphBuilder()

        for rejection in data['rejections']:
            # 找到关联的 HIS 明细
            related_his = [
                d for d in data['his_details']
                if d.patient_id == rejection.patient_id
            ]

            # 找到关联的医保项目
            related_insurance = [
                item for item in data['insurance_items']
                if any(h.item_code == item.his_item_code for h in related_his)
            ]

            # 找到关联的病案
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

        click.echo(f'构建归因图: {graph_builder.node_count} 个节点, {graph_builder.edge_count} 条边')

        # 保存图到输出目录
        import pickle
        graph_path = output_path / 'graph.pkl'
        with open(graph_path, 'wb') as f:
            pickle.dump(graph_builder, f)
        click.echo(f'归因图已保存到: {graph_path}')

        click.echo('数据加载完成!')

    except ParserError as e:
        click.echo(f'数据解析错误: {e}', err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f'错误: {e}', err=True)
        sys.exit(1)


@cli.command()
@click.option('--input', '-i', required=True, help='输入数据目录路径（包含 graph.pkl）')
@click.option('--output', '-o', required=True, help='输出目录路径')
def attribute(input: str, output: str):
    """执行归因分析，生成科室归因报告"""
    click.echo(f'开始归因分析: {input}')

    input_path = Path(input)
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)

    # 加载图
    graph_path = input_path / 'graph.pkl'
    if not graph_path.exists():
        click.echo(f'错误: 未找到归因图文件 {graph_path}', err=True)
        click.echo('请先运行 load 命令加载数据')
        sys.exit(1)

    try:
        import pickle
        with open(graph_path, 'rb') as f:
            graph_builder: GraphBuilder = pickle.load(f)

        click.echo(f'加载归因图: {graph_builder.node_count} 个节点, {graph_builder.edge_count} 条边')

        # 执行归因
        engine = AttributionEngine(graph_builder)

        # 获取归因结果
        result = engine.get_attribution_result_dict()

        click.echo(f'归因分析完成:')
        click.echo(f'  - 涉及科室数: {result["total_depts"]}')
        click.echo(f'  - 拒付总金额: ¥{result["total_amount"]:.2f}')

        for dept_info in result['departments']:
            click.echo(f'    科室: {dept_info["dept"]}, 金额: ¥{dept_info["total_amount"]:.2f}, 笔数: {dept_info["rejection_count"]}')

        # 保存归因结果
        import json
        result_path = output_path / 'attribution_result.json'
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        click.echo(f'归因结果已保存到: {result_path}')

        click.echo('归因分析完成!')

    except Exception as e:
        click.echo(f'错误: {e}', err=True)
        sys.exit(1)


@cli.command()
@click.option('--input', '-i', required=True, help='输入数据目录路径（包含 graph.pkl 和 attribution_result.json）')
@click.option('--output', '-o', required=True, help='输出目录路径')
@click.option('--format', '-f', type=click.Choice(['dot', 'csv', 'txt', 'all']), default='all', help='输出格式')
def output(input: str, output: str, format: str):
    """导出归因结果为 DOT/CSV/TXT 格式"""
    click.echo(f'开始导出结果: {input} -> {output} [{format}]')

    input_path = Path(input)
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)

    # 加载图和归因结果
    graph_path = input_path / 'graph.pkl'
    result_path = input_path / 'attribution_result.json'

    if not graph_path.exists():
        click.echo(f'错误: 未找到归因图文件 {graph_path}', err=True)
        sys.exit(1)

    if not result_path.exists():
        click.echo(f'错误: 未找到归因结果文件 {result_path}', err=True)
        sys.exit(1)

    try:
        import pickle
        import json

        with open(graph_path, 'rb') as f:
            graph_builder: GraphBuilder = pickle.load(f)

        with open(result_path, 'r', encoding='utf-8') as f:
            attribution_result = json.load(f)

        click.echo(f'加载归因图: {graph_builder.node_count} 个节点, {graph_builder.edge_count} 条边')

        # 创建归因引擎
        engine = AttributionEngine(graph_builder)

        # 根据格式导出
        outputs = {}

        if format in ['dot', 'all']:
            from src.output_formatter import format_dot, write_dot_file
            dot_content = format_dot(engine, graph_builder)
            dot_path = output_path / 'attribution.dot'
            write_dot_file(dot_content, str(dot_path))
            outputs['dot'] = str(dot_path)
            click.echo(f'DOT 文件已导出: {dot_path}')

        if format in ['csv', 'all']:
            from src.output_formatter import format_attribution_csv, write_csv_file
            csv_content = format_attribution_csv(engine)
            csv_path = output_path / 'dept_attribution.csv'
            write_csv_file(csv_content, str(csv_path))
            outputs['csv'] = str(csv_path)
            click.echo(f'CSV 文件已导出: {csv_path}')

        if format in ['txt', 'all']:
            from src.output_formatter import format_appeal_draft_txt, write_txt_file
            txt_content = format_appeal_draft_txt(engine)
            txt_path = output_path / 'appeal_draft.txt'
            write_txt_file(txt_content, str(txt_path))
            outputs['txt'] = str(txt_path)
            click.echo(f'TXT 文件已导出: {txt_path}')

        click.echo(f'导出完成! 共导出 {len(outputs)} 个文件')
        for fmt, path in outputs.items():
            click.echo(f'  - {fmt}: {path}')

    except Exception as e:
        click.echo(f'错误: {e}', err=True)
        sys.exit(1)


def run_pipeline(input_dir: str, output_dir: str, format: str = 'all') -> dict:
    """端到端运行流程

    参数：
        input_dir: 输入数据目录
        output_dir: 输出目录
        format: 输出格式

    返回：
        输出文件路径字典
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 1. 加载数据
    files = {
        'rejection': input_path / 'rejection.csv',
        'his': input_path / 'his_detail.csv',
        'insurance': input_path / 'insurance_item.csv',
        'medical_record': input_path / 'medical_record.csv'
    }

    data = load_all_data(
        str(files['rejection']),
        str(files['his']),
        str(files['insurance']),
        str(files['medical_record'])
    )

    # 2. 构建图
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

    # 3. 执行归因
    engine = AttributionEngine(graph_builder)

    # 4. 导出结果
    return export_all(engine, graph_builder, str(output_path))


if __name__ == '__main__':
    cli()