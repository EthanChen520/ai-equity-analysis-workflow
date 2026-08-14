"""将显式验证过的 SEC facts 转换为 canonical facts。"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable, Sequence

from .canonical_schema import CanonicalFact
from .mapping_registry import MappingRegistry, MappingRule


def _tag_items(company_facts: dict[str, Any], qualified_tag: str, unit: str) -> list[dict[str, Any]]:
    namespace, tag = qualified_tag.split(":", 1)
    fact = company_facts.get("facts", {}).get(namespace, {}).get(tag)
    if not fact:
        return []
    return list(fact.get("units", {}).get(unit, []))


def _find_reported_fact(company_facts: dict[str, Any], rule: MappingRule) -> dict[str, Any] | None:
    """仅接受规则明确指定的 tag/context，不做名称相似匹配。"""

    matches: list[dict[str, Any]] = []
    for source_tag in rule.source_tags:
        for item in _tag_items(company_facts, source_tag, rule.unit):
            if (
                item.get("accn") == rule.accession
                and item.get("form") == "10-K"
                and item.get("fp") == "FY"
                and item.get("start") == rule.period_start
                and item.get("end") == rule.period_end
            ):
                matches.append({**item, "_source_tag": source_tag})
    if len(matches) > 1:
        raise ValueError(f"Ambiguous SEC observations for {rule.rule_id}")
    return matches[0] if matches else None


def normalize_annual_facts(
    company_facts: dict[str, Any],
    registry: MappingRegistry,
    company_cik: int,
    canonical_fields: Sequence[str],
    fiscal_years: Iterable[int],
) -> list[CanonicalFact]:
    """按 registry 生成年度 canonical facts；缺失 observation 显式输出 unavailable。"""

    output: list[CanonicalFact] = []
    for canonical_field in canonical_fields:
        for fiscal_year in fiscal_years:
            rule = registry.resolve(canonical_field, company_cik, fiscal_year)
            if rule is None:
                output.append(
                    CanonicalFact(
                        canonical_field=canonical_field,
                        value=None,
                        unit="",
                        fiscal_year=fiscal_year,
                        fiscal_quarter="FY",
                        period_start="",
                        period_end="",
                        duration="12M",
                        source_tag="",
                        source_form="",
                        accession="",
                        mapping_method="",
                        validation_status="unavailable",
                    )
                )
                continue
            if rule.mapping_type == "derived":
                raise ValueError("Derived rules require explicit component facts")
            item = _find_reported_fact(company_facts, rule)
            output.append(
                CanonicalFact(
                    canonical_field=canonical_field,
                    value=item.get("val") if item else None,
                    unit=rule.unit,
                    fiscal_year=fiscal_year,
                    fiscal_quarter="FY",
                    period_start=rule.period_start,
                    period_end=rule.period_end,
                    duration="12M",
                    source_tag=item.get("_source_tag", rule.source_tags[0]) if item else rule.source_tags[0],
                    source_form=item.get("form", "10-K") if item else "10-K",
                    accession=rule.accession,
                    mapping_method=rule.mapping_method,
                    validation_status=rule.validation_status if item else "unavailable",
                    filed_date=item.get("filed", "") if item else "",
                    mapping_rule_id=rule.rule_id,
                )
            )
    return output


def write_canonical_csv(facts: Sequence[CanonicalFact], output_path: Path) -> None:
    """以稳定 schema 写出便于人工审核的 CSV。"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CanonicalFact.column_names())
        writer.writeheader()
        writer.writerows(fact.to_dict() for fact in facts)
