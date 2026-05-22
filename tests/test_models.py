"""Tests for Pydantic data models."""

from datetime import date
import pytest
from src.models import RejectionRecord, HisDetail, InsuranceItem, MedicalRecord


def test_rejection_record_valid():
    record = RejectionRecord(
        patient_id="P001",
        settlement_date=date(2026, 1, 15),
        rejected_amount=1200.50,
        rejection_code="R001",
        dept="心内科",
        doctor_id="D001"
    )
    assert record.patient_id == "P001"
    assert record.rejected_amount == 1200.50


def test_rejection_record_empty_field_rejected():
    with pytest.raises(ValueError):
        RejectionRecord(
            patient_id="",
            settlement_date=date(2026, 1, 15),
            rejected_amount=1200.50,
            rejection_code="R001",
            dept="心内科"
        )


def test_his_detail_valid():
    detail = HisDetail(
        patient_id="P001",
        item_code="001",
        item_name="检查费",
        price=100.0,
        quantity=1.0,
        dept="心内科",
        billing_date=date(2026, 1, 15)
    )
    assert detail.item_code == "001"


def test_insurance_item_valid():
    item = InsuranceItem(
        his_item_code="001",
        insurance_item_code="I001",
        item_name="检查费",
        category="检查"
    )
    assert item.his_item_code == "001"


def test_medical_record_valid():
    record = MedicalRecord(
        patient_id="P001",
        main_diagnosis="冠心病",
        surgery_code="S001",
        admission_date=date(2026, 1, 10)
    )
    assert record.main_diagnosis == "冠心病"


def test_rejection_record_negative_amount_rejected():
    with pytest.raises(ValueError):
        RejectionRecord(
            patient_id="P001",
            settlement_date=date(2026, 1, 15),
            rejected_amount=-100,
            rejection_code="R001",
            dept="心内科"
        )