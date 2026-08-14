"""Canonical financial fact 的最小数据结构。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any


@dataclass(frozen=True)
class CanonicalFact:
    """保存规范化数值及其最小可追溯 lineage。"""

    canonical_field: str
    value: int | float | None
    unit: str
    fiscal_year: int
    fiscal_quarter: str
    period_start: str
    period_end: str
    duration: str
    source_tag: str
    source_form: str
    accession: str
    mapping_method: str
    validation_status: str
    filed_date: str = ""
    mapping_rule_id: str = ""

    @classmethod
    def column_names(cls) -> tuple[str, ...]:
        """返回稳定的 CSV column 顺序。"""

        return tuple(item.name for item in fields(cls))

    def to_dict(self) -> dict[str, Any]:
        """转换为便于 CSV 输出的字典。"""

        return asdict(self)
