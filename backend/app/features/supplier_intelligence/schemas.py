from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SupplierOffer(BaseModel):
    """A single product offer provided by a supplier."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    supplier_id: str = Field(min_length=1)
    supplier_name: str = Field(min_length=1)
    sku: str = Field(min_length=1)
    product_name: str = Field(min_length=1)
    source_row_number: int = Field(ge=2)

    unit_price: Decimal = Field(gt=0)

    currency: str = Field(
        pattern=r"^[A-Z]{3}$"
    )

    available_quantity: int = Field(ge=0)

    last_updated: datetime





class RejectedSupplierRow(BaseModel): 
    row_number: int
    errors: list[str]


class SupplierParseResult(BaseModel):
    offers: list[SupplierOffer] = Field(default_factory=list)
    rejected_rows: list[RejectedSupplierRow] = Field(
        default_factory=list
    )
    



class SourcingRequest(BaseModel):
    """Input required to evaluate supplier offers."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    sku: str = Field(min_length=1)
    requested_quantity: int = Field(gt=0)
    available_quantity: int = Field(ge=0)

    


class SupplierRecommendation(BaseModel):
    """A supplier capable of fulfilling the entire shortage."""

    supplier_id: str
    supplier_name: str
    sku: str
    available_quantity: int
    unit_price: Decimal
    required_quantity: int
    estimated_total_cost: Decimal
    currency: str

    



class SourcingResult(BaseModel):
    """Final supplier sourcing evaluation."""

    sku: str
    requested_quantity: int
    internal_available_quantity: int
    shortage_quantity: int

    recommendations: list[SupplierRecommendation] = Field(
        default_factory=list
    )

    rejected_rows: list[RejectedSupplierRow] = Field(
        default_factory=list
    )




class SupplierRecommendationRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    sku: str = Field(min_length=1)
    requested_quantity: int = Field(gt=0)
