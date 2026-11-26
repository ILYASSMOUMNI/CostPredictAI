from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Form(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True
    )


class Login(Form):
    email: str = Field(
        min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    password: str = Field(min_length=1, max_length=128)


class Registration(Login):
    password: str = Field(min_length=10, max_length=128)
    organization: str = Field(min_length=1, max_length=160)


class Refresh(Form):
    refresh_token: str


class SectorForm(Form):
    sector: str = Field(min_length=1, max_length=200)


class Prediction(SectorForm):
    horizon: Literal[1, 3, 6]

class BudgetStress(Prediction):
    budget: float = Field(gt=0, le=1e13)
    exposure: float = Field(ge=0, le=100)
    quantity_change: float = Field(default=0, ge=-100, le=1000)


class Rule(SectorForm):
    threshold: float = Field(gt=0, le=100)


class Budget(Form):
    budget: float = Field(gt=0, le=1e13)
    exposure: float = Field(ge=0, le=100)
    price_change: float = Field(ge=-100, le=1000)
    quantity_change: float = Field(default=0, ge=-100, le=1000)
    horizon: int = Field(ge=1, le=60)


class Release(Form):
    name: str = Field(pattern=r"^ipp-[a-f0-9]{12}-h[136]$")
    version: int = Field(ge=1)
