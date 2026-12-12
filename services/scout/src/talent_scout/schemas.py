from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Currency = Literal["INR", "USD", "GBP", "EUR", "CAD", "AUD"]
Country = Literal["in", "us", "gb", "ca", "au", "de", "fr", "nl"]
CURRENCIES = {
    "in": "INR",
    "us": "USD",
    "gb": "GBP",
    "ca": "CAD",
    "au": "AUD",
    "de": "EUR",
    "fr": "EUR",
    "nl": "EUR",
}


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Preferences(Input):
    currency: Currency | None = None


class Request(Preferences):
    role: Text
    location: Text
    country: Country
    seniority: Literal["Any", "Junior", "Mid", "Senior"] = "Any"
    work_mode: Literal["Any", "Remote", "On-site", "Hybrid"] = "Any"


class Clarification(BaseModel):
    role: Text
    location: Text
    questions: list[Text] = Field(max_length=3)


class Plan(Input):
    titles: list[Text] = Field(min_length=1, max_length=4)
    location: Text
    days: int = Field(ge=1, le=90)
    max_days: int = Field(ge=1, le=90)
    target: int = Field(ge=1, le=500)

    @model_validator(mode="after")
    def check_window(self):
        if self.days > self.max_days:
            raise ValueError("Initial window exceeds approved limit")
        return self


class Reply(Input):
    pause_id: Text
    answers: list[Text] | None = Field(None, min_length=1, max_length=3)
    plan: Plan | None = None


class Posting(BaseModel):
    id: Text
    title: Text
    company: Text
    location: Text
    description: str
    posted: date
    url: str
    low: float | None = Field(None, ge=0, allow_inf_nan=False)
    high: float | None = Field(None, ge=0, allow_inf_nan=False)
    period: Literal["hour", "year", "unknown"] = "year"
    currency: Currency


class Finding(BaseModel):
    id: Text
    skills: list[Text] = Field(max_length=30)


class Batch(BaseModel):
    findings: list[Finding]
    demand_signal: Text
    pay_signal: Text


class Insight(BaseModel):
    topic: str
    text: str
    count: int
    confidence: Literal["High", "Medium", "Low"]
    evidence_ids: list[str]


class Narrative(BaseModel):
    summary: list[Text] = Field(min_length=2, max_length=3)
    suggested_title: Text
    outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: Text


class Brief(Narrative):
    location: str = ""
    insights: list[Insight]
    salary_band: list[float] | None
    top_skills: list[str]
    currency: Currency
    metrics: dict
    run_notes: list[str]
    sources: list[dict[str, str]]
    demo: bool
