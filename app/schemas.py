from datetime import date
from enum import Enum
from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    VALIDATED = "VALIDATED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    FAILED = "FAILED"


class LineItem(BaseModel):
    description: str = Field(..., min_length=1)
    quantity: float = Field(..., ge=0)
    unit_price: float = Field(..., ge=0)


class InvoiceExtraction(BaseModel):
    vendor: str = Field(..., min_length=1)
    date: date
    currency: str = Field(..., pattern=r"^[A-Z]{3}$")
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: float = Field(..., ge=0)
    tax: float = Field(default=0.0, ge=0)
    discount: float = Field(default=0.0, ge=0)
    total: float = Field(..., ge=0)