from typing import Literal

from pydantic import BaseModel, Field


class ConsentIn(BaseModel):
    agreed: bool
    sensitive_consent: bool
    version: str | None = Field(default=None, max_length=40)


class ProfileIn(BaseModel):
    sex: Literal["male", "female", "other"]
    age: int = Field(ge=12, le=110)
    height_cm: float = Field(ge=80, le=250)
    weight_kg: float = Field(ge=20, le=300)
    is_pregnant: bool = False
    chronic_conditions: list[str] = Field(default_factory=list, max_length=20)
    medications: list[str] = Field(default_factory=list, max_length=30)
    symptoms: list[str] = Field(default_factory=list, max_length=20)
    exercise: str = Field(default="", max_length=40)
    goal: str = Field(default="", max_length=120)


class DemoReportIn(BaseModel):
    sample_id: str = Field(min_length=1, max_length=60)


class ReviewItem(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    value: float | None = None
    value_text: str | None = Field(default=None, max_length=200)
    confirmed: bool | None = None


class ReviewIn(BaseModel):
    items: list[ReviewItem] = Field(min_length=1, max_length=200)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=300)
