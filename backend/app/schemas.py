"""Request validation. Money is always integer cents; timestamps are timezone-aware."""
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Status = Literal["active", "disabled"]
Cents = Annotated[int, Field(strict=True, ge=0, le=100_000_000)]
Identifier = Annotated[int, Field(strict=True, gt=0)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Position(InputModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)

    @field_validator("lat", "lng", mode="before")
    @classmethod
    def no_boolean_coordinates(cls, value):
        if isinstance(value, bool):
            raise ValueError("经纬度必须是数值")
        return value


class StatusInput(InputModel):
    status: Status


class StoreInput(Position):
    name: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=300)
    status: Status = "active"


class ProductInput(InputModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=40)
    price_cents: Cents
    status: Status = "active"


class CouponInput(InputModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=40)
    type: Literal["amount", "discount"]
    amount_cents: Annotated[int, Field(strict=True, gt=0, le=100_000_000)] | None = None
    discount_percent: Annotated[int, Field(strict=True, ge=1, le=99)] | None = None
    min_spend_cents: Cents = 0
    stock_total: int = Field(strict=True, ge=1, le=1_000_000)
    start_at: datetime
    end_at: datetime
    status: Status = "active"
    description: str = Field(default="", max_length=5000)
    store_ids: list[Identifier] = Field(min_length=1, max_length=1000)
    product_ids: list[Identifier] = Field(min_length=1, max_length=1000)

    @field_validator("start_at", "end_at")
    @classmethod
    def require_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("有效时间必须包含时区")
        return value.astimezone(timezone.utc)

    @field_validator("store_ids", "product_ids")
    @classmethod
    def deduplicate_ids(cls, value):
        return sorted(set(value))

    @model_validator(mode="after")
    def validate_rules(self):
        if self.end_at <= self.start_at:
            raise ValueError("结束时间必须晚于开始时间")
        if self.type == "amount":
            if self.amount_cents is None:
                raise ValueError("满减券必须填写优惠金额")
            if self.discount_percent is not None:
                raise ValueError("满减券不能同时填写折扣比例")
            if self.min_spend_cents > 0 and self.amount_cents > self.min_spend_cents:
                raise ValueError("满减金额不能超过使用门槛；无门槛券请将门槛设为 0")
        else:
            if self.discount_percent is None:
                raise ValueError("折扣券必须填写折扣比例")
            if self.amount_cents is not None:
                raise ValueError("折扣券不能同时填写优惠金额")
        return self
