"""Tests for CSV parser module."""

import csv
import tempfile
from pathlib import Path

import pytest

from src.parser import (
    parse_rejection_csv,
    parse_his_detail_csv,
    parse_insurance_item_csv,
    parse_medical_record_csv,
    ParserError
)


class TestParseRejectionCsv:
    def test_valid_rejection_csv(self):
        content = (
            "patient_id,settlement_date,rejected_amount,rejection_code,dept,doctor_id\n"
            "P001,2024-01-15,150.50,R01,内科,Dr001\n"
            "P002,2024-01-16,200.00,R02,外科,\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        records = parse_rejection_csv(path)
        assert len(records) == 2
        assert records[0].patient_id == "P001"
        assert records[0].rejected_amount == 150.50
        assert records[0].doctor_id == "Dr001"
        assert records[1].doctor_id is None

    def test_missing_column_raises_error(self):
        content = (
            "patient_id,settlement_date,rejected_amount,dept\n"
            "P001,2024-01-15,150.50,内科\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        with pytest.raises(ParserError, match="Missing required column"):
            parse_rejection_csv(path)

    def test_invalid_date_raises_error(self):
        content = (
            "patient_id,settlement_date,rejected_amount,rejection_code,dept,doctor_id\n"
            "P001,2024/01/15,150.50,R01,内科,Dr001\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        with pytest.raises(ParserError, match="Invalid date format"):
            parse_rejection_csv(path)


class TestParseHisDetailCsv:
    def test_valid_his_detail_csv(self):
        content = (
            "patient_id,item_code,item_name,price,quantity,dept,billing_date\n"
            "P001,I001,血常规,25.00,1.0,检验科,2024-01-15\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        records = parse_his_detail_csv(path)
        assert len(records) == 1
        assert records[0].item_code == "I001"
        assert records[0].price == 25.00


class TestParseInsuranceItemCsv:
    def test_valid_insurance_item_csv(self):
        content = (
            "his_item_code,insurance_item_code,item_name,category\n"
            "I001,INS001,血清淀粉样蛋白A,检验\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        records = parse_insurance_item_csv(path)
        assert len(records) == 1
        assert records[0].insurance_item_code == "INS001"


class TestParseMedicalRecordCsv:
    def test_valid_medical_record_csv(self):
        content = (
            "patient_id,main_diagnosis,surgery_code,admission_date\n"
            "P001,肺炎,J18.9,2024-01-10\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        records = parse_medical_record_csv(path)
        assert len(records) == 1
        assert records[0].main_diagnosis == "肺炎"
        assert records[0].surgery_code == "J18.9"

    def test_optional_surgery_code(self):
        content = (
            "patient_id,main_diagnosis,surgery_code,admission_date\n"
            "P001,肺炎,ROOT001,2024-01-10\n"
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(content)
            path = f.name

        records = parse_medical_record_csv(path)
        assert len(records) == 1
        assert records[0].surgery_code == "ROOT001"


class TestLoadAllData:
    def test_load_all_data_success(self):
        rejection_content = (
            "patient_id,settlement_date,rejected_amount,rejection_code,dept,doctor_id\n"
            "P001,2024-01-15,150.50,R01,内科,Dr001\n"
        )
        his_content = (
            "patient_id,item_code,item_name,price,quantity,dept,billing_date\n"
            "P001,I001,血常规,25.00,1.0,内科,2024-01-15\n"
        )
        insurance_content = (
            "his_item_code,insurance_item_code,item_name,category\n"
            "I001,INS001,血清淀粉样蛋白A,检验\n"
        )
        record_content = (
            "patient_id,main_diagnosis,surgery_code,admission_date\n"
            "P001,肺炎,J18.9,2024-01-10\n"
        )

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(rejection_content)
            rejection_path = f.name

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(his_content)
            his_path = f.name

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(insurance_content)
            insurance_path = f.name

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(record_content)
            record_path = f.name

        from src.parser import load_all_data
        result = load_all_data(rejection_path, his_path, insurance_path, record_path)

        assert len(result['rejections']) == 1
        assert len(result['his_details']) == 1
        assert len(result['insurance_items']) == 1
        assert len(result['medical_records']) == 1

    def test_load_all_data_file_not_found(self):
        from src.parser import load_all_data, ParserError

        with pytest.raises(ParserError, match="File not found"):
            load_all_data(
                "nonexistent_rejection.csv",
                "nonexistent_his.csv",
                "nonexistent_insurance.csv",
                "nonexistent_record.csv"
            )