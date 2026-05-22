"""CSV parser module for rejection attribution engine."""

import csv
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from .models import RejectionRecord, HisDetail, InsuranceItem, MedicalRecord


class ParserError(Exception):
    """Parser-specific exception."""
    pass


def _parse_date(value: str) -> date:
    """Parse date string in YYYY-MM-DD format."""
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as e:
        raise ParserError(f"Invalid date format '{value}': {e}")


def parse_rejection_csv(filepath: str) -> List[RejectionRecord]:
    """Parse rejection records from CSV file.

    Args:
        filepath: Path to rejection CSV file

    Returns:
        List of RejectionRecord objects

    Raises:
        ParserError: If CSV format is invalid or required fields are missing
    """
    path = Path(filepath)
    if not path.exists():
        raise ParserError(f"File not found: {filepath}")

    records = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):
            try:
                record = RejectionRecord(
                    patient_id=row['patient_id'].strip(),
                    settlement_date=_parse_date(row['settlement_date']),
                    rejected_amount=float(row['rejected_amount']),
                    rejection_code=row['rejection_code'].strip(),
                    dept=row['dept'].strip(),
                    doctor_id=row.get('doctor_id', '').strip() or None
                )
                records.append(record)
            except KeyError as e:
                raise ParserError(f"Row {row_num}: Missing required column {e}")
            except (ValueError, ParserError) as e:
                raise ParserError(f"Row {row_num}: {e}")

    return records


def parse_his_detail_csv(filepath: str) -> List[HisDetail]:
    """Parse HIS detail records from CSV file.

    Args:
        filepath: Path to HIS detail CSV file

    Returns:
        List of HisDetail objects

    Raises:
        ParserError: If CSV format is invalid
    """
    path = Path(filepath)
    if not path.exists():
        raise ParserError(f"File not found: {filepath}")

    records = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):
            try:
                record = HisDetail(
                    patient_id=row['patient_id'].strip(),
                    item_code=row['item_code'].strip(),
                    item_name=row['item_name'].strip(),
                    price=float(row['price']),
                    quantity=float(row['quantity']),
                    dept=row['dept'].strip(),
                    billing_date=_parse_date(row['billing_date'])
                )
                records.append(record)
            except KeyError as e:
                raise ParserError(f"Row {row_num}: Missing required column {e}")
            except (ValueError, ParserError) as e:
                raise ParserError(f"Row {row_num}: {e}")

    return records


def parse_insurance_item_csv(filepath: str) -> List[InsuranceItem]:
    """Parse insurance item mapping from CSV file.

    Args:
        filepath: Path to insurance item CSV file

    Returns:
        List of InsuranceItem objects

    Raises:
        ParserError: If CSV format is invalid
    """
    path = Path(filepath)
    if not path.exists():
        raise ParserError(f"File not found: {filepath}")

    records = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):
            try:
                record = InsuranceItem(
                    his_item_code=row['his_item_code'].strip(),
                    insurance_item_code=row['insurance_item_code'].strip(),
                    item_name=row['item_name'].strip(),
                    category=row['category'].strip()
                )
                records.append(record)
            except KeyError as e:
                raise ParserError(f"Row {row_num}: Missing required column {e}")
            except (ValueError, ParserError) as e:
                raise ParserError(f"Row {row_num}: {e}")

    return records


def parse_medical_record_csv(filepath: str) -> List[MedicalRecord]:
    """Parse medical records (病案首页) from CSV file.

    Args:
        filepath: Path to medical record CSV file

    Returns:
        List of MedicalRecord objects

    Raises:
        ParserError: If CSV format is invalid
    """
    path = Path(filepath)
    if not path.exists():
        raise ParserError(f"File not found: {filepath}")

    records = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):
            try:
                record = MedicalRecord(
                    patient_id=row['patient_id'].strip(),
                    main_diagnosis=row['main_diagnosis'].strip(),
                    surgery_code=row.get('surgery_code', '').strip() or None,
                    admission_date=_parse_date(row['admission_date'])
                )
                records.append(record)
            except KeyError as e:
                raise ParserError(f"Row {row_num}: Missing required column {e}")
            except (ValueError, ParserError) as e:
                raise ParserError(f"Row {row_num}: {e}")

    return records


def load_all_data(
    rejection_path: str,
    his_path: str,
    insurance_path: str,
    record_path: str
) -> dict:
    """Load all data sources and return as a dictionary.

    Args:
        rejection_path: Path to rejection CSV file
        his_path: Path to HIS detail CSV file
        insurance_path: Path to insurance item CSV file
        record_path: Path to medical record CSV file

    Returns:
        Dictionary with keys: 'rejections', 'his_details', 'insurance_items', 'medical_records'

    Raises:
        ParserError: If any data source fails to load
    """
    errors = []

    # Load rejections
    try:
        rejections = parse_rejection_csv(rejection_path)
    except ParserError as e:
        errors.append(f"Rejection CSV: {e}")

    # Load HIS details
    try:
        his_details = parse_his_detail_csv(his_path)
    except ParserError as e:
        errors.append(f"HIS detail CSV: {e}")

    # Load insurance items
    try:
        insurance_items = parse_insurance_item_csv(insurance_path)
    except ParserError as e:
        errors.append(f"Insurance item CSV: {e}")

    # Load medical records
    try:
        medical_records = parse_medical_record_csv(record_path)
    except ParserError as e:
        errors.append(f"Medical record CSV: {e}")

    if errors:
        raise ParserError(f"Data loading errors: {'; '.join(errors)}")

    return {
        'rejections': rejections,
        'his_details': his_details,
        'insurance_items': insurance_items,
        'medical_records': medical_records
    }