"""显式 SEC-to-canonical mapping registry。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence


MAPPING_TYPES = frozenset({"standard", "company_specific", "year_aware", "derived"})


@dataclass(frozen=True)
class MappingRule:
    """描述一条经过人工确认的 mapping rule。"""

    rule_id: str
    canonical_field: str
    mapping_type: str
    source_tags: tuple[str, ...]
    mapping_method: str
    validation_status: str
    unit: str = "USD"
    company_cik: int | None = None
    fiscal_year: int | None = None
    accession: str = ""
    period_start: str = ""
    period_end: str = ""
    derived_from: tuple[str, ...] = ()
    operation: str = ""

    def __post_init__(self) -> None:
        if self.mapping_type not in MAPPING_TYPES:
            raise ValueError(f"Unsupported mapping type: {self.mapping_type}")
        if self.mapping_type == "derived" and (not self.derived_from or self.operation != "sum"):
            raise ValueError("Derived mapping currently requires derived_from and operation='sum'")

    def derive(self, components: Mapping[str, int | float | None]) -> int | float | None:
        """按确定性公式生成 derived value；任一组成项缺失则保持缺失。"""

        if self.mapping_type != "derived":
            raise ValueError("Only derived rules can derive a value")
        values = [components.get(field) for field in self.derived_from]
        if any(value is None for value in values):
            return None
        return sum(value for value in values if value is not None)


class MappingRegistry:
    """按 company/year 优先级解析显式规则。"""

    def __init__(self, rules: Sequence[MappingRule] = ()) -> None:
        self._rules = list(rules)

    def register(self, rule: MappingRule) -> None:
        self._rules.append(rule)

    def resolve(self, canonical_field: str, company_cik: int, fiscal_year: int) -> MappingRule | None:
        candidates = [
            rule
            for rule in self._rules
            if rule.canonical_field == canonical_field
            and rule.company_cik in (None, company_cik)
            and rule.fiscal_year in (None, fiscal_year)
        ]
        if not candidates:
            return None
        return max(
            candidates,
            key=lambda rule: (
                rule.fiscal_year == fiscal_year,
                rule.company_cik == company_cik,
                rule.mapping_type == "derived",
            ),
        )

    @property
    def rules(self) -> tuple[MappingRule, ...]:
        return tuple(self._rules)


CL_CIK = 21665
CL_ANNUAL_ACCESSIONS = {
    2021: "0000021665-22-000003",
    2022: "0000021665-23-000007",
    2023: "0000021665-24-000003",
    2024: "0000021665-25-000008",
    2025: "0000021665-26-000006",
}
CL_VALIDATED_TAGS = {
    "revenue": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
    "capex": "us-gaap:PaymentsToAcquireProductiveAssets",
    "depreciation_and_amortization": "us-gaap:DepreciationDepletionAndAmortization",
}


def build_cl_v1_registry() -> MappingRegistry:
    """建立仅含 CL 三个已验证年度字段的 V1 registry。"""

    rules: list[MappingRule] = []
    for canonical_field, source_tag in CL_VALIDATED_TAGS.items():
        for fiscal_year, accession in CL_ANNUAL_ACCESSIONS.items():
            rules.append(
                MappingRule(
                    rule_id=f"cl-{canonical_field}-{fiscal_year}-v1",
                    canonical_field=canonical_field,
                    mapping_type="year_aware",
                    source_tags=(source_tag,),
                    mapping_method="direct_validated",
                    validation_status="direct_validated",
                    company_cik=CL_CIK,
                    fiscal_year=fiscal_year,
                    accession=accession,
                    period_start=f"{fiscal_year}-01-01",
                    period_end=f"{fiscal_year}-12-31",
                )
            )
    return MappingRegistry(rules)
