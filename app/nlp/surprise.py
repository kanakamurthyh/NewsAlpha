"""Numerical fact extraction and surprise calculations."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.events import NumericalFact

NUMBER_RE = re.compile(
    r"(?P<currency>Rs\.?|INR|₹|\$)?\s*(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>crore|billion|million|%|percent|MW|units)?",
    re.IGNORECASE,
)

FACT_NAMES = {
    "revenue": "revenue",
    "sales": "revenue",
    "profit": "profit",
    "ebitda": "ebitda",
    "eps": "earnings_per_share",
    "order": "order_value",
    "contract": "contract_value",
    "growth": "growth",
    "margin": "margin",
    "capacity": "capacity",
}


class SurpriseResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectation_status: str
    surprise: float | None = None
    actual_vs_previous: float | None = None
    actual_vs_guidance: float | None = None
    event_rarity: float = Field(ge=0.0, le=1.0, default=0.5)
    notes: list[str] = Field(default_factory=list)


def extract_numerical_facts(text: str) -> list[NumericalFact]:
    facts: list[NumericalFact] = []
    for match in NUMBER_RE.finditer(text):
        unit = match.group("unit") or "number"
        currency = match.group("currency")
        value = float(match.group("value"))
        context_start = max(0, match.start() - 50)
        context_end = min(len(text), match.end() + 50)
        context = text[context_start:context_end].strip()
        context_lower = context.lower()
        name = next(
            (fact_name for keyword, fact_name in FACT_NAMES.items() if keyword in context_lower),
            "reported_value",
        )
        if unit == "number" and currency is None and name == "reported_value":
            continue
        facts.append(
            NumericalFact(
                name=name,
                value=value,
                unit=unit,
                currency=currency,
                period=None,
                role="actual",
                confidence=0.62,
                supporting_text=context,
            )
        )
    return facts


class SurpriseEngine:
    epsilon = 1e-9

    def calculate(
        self,
        *,
        actual: float | None,
        expected: float | None = None,
        previous: float | None = None,
        guidance: float | None = None,
        event_rarity: float = 0.5,
    ) -> SurpriseResult:
        notes: list[str] = []
        surprise = None
        status = "unavailable"
        if actual is not None and expected is not None and abs(expected) > self.epsilon:
            surprise = (actual - expected) / abs(expected)
            status = "available"
        elif actual is not None and expected is not None:
            notes.append("relative surprise is undefined when expected value is zero")
        else:
            notes.append("reliable expectation data unavailable")
        actual_vs_previous = None
        if actual is not None and previous is not None and abs(previous) > self.epsilon:
            actual_vs_previous = (actual - previous) / abs(previous)
        actual_vs_guidance = None
        if actual is not None and guidance is not None and abs(guidance) > self.epsilon:
            actual_vs_guidance = (actual - guidance) / abs(guidance)
        return SurpriseResult(
            expectation_status=status,
            surprise=surprise,
            actual_vs_previous=actual_vs_previous,
            actual_vs_guidance=actual_vs_guidance,
            event_rarity=event_rarity,
            notes=notes,
        )
