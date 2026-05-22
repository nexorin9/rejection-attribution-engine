# Rejection Attribution Engine

## Product Position

Medical insurance rejection attribution tracing tool, targeting **Medical Insurance Office Staff** and **Department Operations Managers**. During the monthly reconciliation cycle, after the insurance platform returns rejection data, users import the rejection list CSV and receive attribution chain visualization, department-level attribution ledger, and appeal material draft.

## Trigger Scenarios

- **Monthly Reconciliation Cycle**: After the insurance platform returns rejection data, the medical insurance office staff imports the rejection list
- **Department Verification**: Department operations managers receive attribution results and confirm with signature
- **Appeal Material Generation**: Medical insurance office assists in generating appeal material drafts

## Minimum Data Contract

### Main Data (Required)

| Field | Type | Description |
|-------|------|-------------|
| patient_id | str | Patient identifier (de-identified) |
| settlement_date | date | Settlement date |
| rejected_amount | decimal | Rejected amount |
| rejection_code | str | Rejection reason code |
| dept | str | Department |
| doctor_id | str | Doctor ID (de-identified) |

### Auxiliary Data

- **HIS Details**: Billing items, price codes, quantity, unit price, department
- **Medical Insurance Diagnosis/Treatment Item Catalog**: HIS item code ↔ Medical insurance diagnosis/treatment item code mapping
- **Medical Record Front Page**: Diagnosis, surgery, operations, length of stay

### Field Ambiguity Conventions

- `rejection_code` to `insurance_item_code` has a many-to-one mapping
- The same patient on the same settlement date may have multiple HIS detail records

## Core Features

1. **Data Parsing**: CSV parsing (HIS settlement + Insurance return + Medical record front page + Medical insurance diagnosis/treatment item catalog), field validation and standardization
2. **Graph Modeling**: NetworkX heterogeneous graph modeling (rejection records → HIS details → departments/doctors), BFS attribution path search
3. **Attribution Aggregation**: Department-level attribution aggregation, sorted by rejected amount in descending order
4. **Output Formats**:
   - DOT visualization graph (rendered by Graphviz)
   - CSV department attribution ledger (for department verification signature)
   - TXT appeal material draft (neutral phrasing)

## Technical Architecture

```
src/
├── models.py           # Pydantic data models
├── parser.py           # CSV parsing module
├── graph_builder.py    # NetworkX graph modeling
├── attribution_engine.py  # BFS attribution engine
├── output_formatter.py # DOT/CSV/TXT output formatting
├── llm_helper.py       # LLM appeal text assistance (optional)
├── cli.py              # Click CLI entry point
└── config.py           # Configuration module
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Prepare Data

Place CSV files in the `data/` directory, reference the sample file naming in `data/`:

- `rejection.csv` — Rejection list
- `his_detail.csv` — HIS billing details
- `insurance_item.csv` — Medical insurance diagnosis/treatment item catalog
- `medical_record.csv` — Medical record front page

### Run Attribution

```bash
python -m src.cli load --input data/ --output output/
python -m src.cli attribute --input data/ --output output/
python -m src.cli output --input data/ --output output/ --format all
```

### View Output

- `output/attribution.dot` — DOT format attribution path graph
- `output/attribution_by_dept.csv` — Department attribution ledger
- `output/appeal_draft.txt` — Appeal material draft

## Project Status

This project is a Phase 4 execution stage deliverable. Full implementation is defined in task.json.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
