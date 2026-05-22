"""Pydantic data models for rejection attribution engine."""

from datetime import date
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class RejectionRecord(BaseModel):
    """拒付记录数据模型"""
    patient_id: str = Field(..., description="患者ID")
    settlement_date: date = Field(..., description="结算日期")
    rejected_amount: float = Field(..., gt=0, description="拒付金额")
    rejection_code: str = Field(..., description="拒付原因代码")
    dept: str = Field(..., description="科室")
    doctor_id: Optional[str] = Field(None, description="医生ID")

    @field_validator('patient_id', 'rejection_code', 'dept')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()


class HisDetail(BaseModel):
    """HIS计费明细数据模型"""
    patient_id: str = Field(..., description="患者ID")
    item_code: str = Field(..., description="项目编码")
    item_name: str = Field(..., description="项目名称")
    price: float = Field(..., ge=0, description="单价")
    quantity: float = Field(..., gt=0, description="数量")
    dept: str = Field(..., description="科室")
    billing_date: date = Field(..., description="计费日期")

    @field_validator('patient_id', 'item_code', 'dept')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()


class InsuranceItem(BaseModel):
    """医保诊疗项目数据模型"""
    his_item_code: str = Field(..., description="HIS项目编码")
    insurance_item_code: str = Field(..., description="医保诊疗项目编码")
    item_name: str = Field(..., description="项目名称")
    category: str = Field(..., description="分类")

    @field_validator('his_item_code', 'insurance_item_code')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()


class MedicalRecord(BaseModel):
    """病案首页数据模型"""
    patient_id: str = Field(..., description="患者ID")
    main_diagnosis: str = Field(..., description="主诊断")
    surgery_code: Optional[str] = Field(None, description="手术编码")
    admission_date: date = Field(..., description="入院日期")

    @field_validator('patient_id', 'main_diagnosis')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()