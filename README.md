# 拒付归因引擎 (Rejection Attribution Engine)

## 产品定位

医保拒付归因追溯工具，面向**医保办科员**与**科室经管员**。在每月对账周期，医保平台回传拒付数据后，导入拒付清单 CSV，输出归因链条可视化 + 科室归因台账 + 申诉材料草稿。

## 触发场景

- **每月对账周期**：医保平台回传拒付数据后，医保办科员导入拒付清单
- **科室核对**：科室经管员接收归因结果，确认签字
- **申诉材料生成**：医保办协办生成申诉材料草稿

## 最小数据契约

### 主数据（必须）

| 字段 | 类型 | 说明 |
|------|------|------|
| patient_id | str | 患者标识（脱敏） |
| settlement_date | date | 结算日期 |
| rejected_amount | decimal | 拒付金额 |
| rejection_code | str | 拒付原因代码 |
| dept | str | 科室 |
| doctor_id | str | 医生ID（脱敏） |

### 辅助数据

- **HIS明细**：计费项目、物价编码、数量、单价、科室
- **医保诊疗项目目录**：HIS项目编码 ↔ 医保诊疗项目编码映射
- **病案首页**：诊断、手术、操作、住院天数

### 字段歧义约定

- `rejection_code` 与 `insurance_item_code` 存在多对一映射
- 同一患者同一结算日期可能有多条 HIS 明细

## 核心功能

1. **数据解析**：CSV 解析（HIS结算 + 医保回传 + 病案首页 + 医保诊疗项目目录），字段校验与标准化
2. **图建模**：NetworkX 异构图建模（拒付记录→HIS明细→科室/医生），BFS 归因路径搜索
3. **归因聚合**：科室归因聚合，按拒付金额降序排列
4. **输出形态**：
   - DOT 可视化图（Graphviz 渲染）
   - CSV 科室归因台账（科室核对签字用）
   - TXT 申诉材料草稿（中性表述）

## 技术架构

```
src/
├── models.py           # Pydantic 数据模型
├── parser.py           # CSV 解析模块
├── graph_builder.py    # NetworkX 图建模
├── attribution_engine.py  # BFS 归因引擎
├── output_formatter.py # DOT/CSV/TXT 输出格式化
├── llm_helper.py       # LLM 申诉文案辅助（可选）
├── cli.py              # Click CLI 入口
└── config.py           # 配置模块
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 准备数据

将 CSV 文件放入 `data/` 目录，参考 `data/` 下的样例文件命名：

- `rejection.csv` — 拒付清单
- `his_detail.csv` — HIS 计费明细
- `insurance_item.csv` — 医保诊疗项目目录
- `medical_record.csv` — 病案首页

### 运行归因

```bash
python -m src.cli load --input data/ --output output/
python -m src.cli attribute --input data/ --output output/
python -m src.cli output --input data/ --output output/ --format all
```

### 查看输出

- `output/attribution.dot` — DOT 格式归因路径图
- `output/attribution_by_dept.csv` — 科室归因台账
- `output/appeal_draft.txt` — 申诉材料草稿

## 项目状态

本项目为 Phase 4 执行阶段产出，完整实现见 task.json 定义。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAcqvbWW92zabJdCmN3CSwpsVM6sd` |