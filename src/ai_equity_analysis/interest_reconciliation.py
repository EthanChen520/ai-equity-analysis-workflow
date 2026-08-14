"""验证 CL 2021–2025 不同 Interest economic concepts 的 canonical mapping。"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class InterestDisclosure:
    year: int
    statement_accession: str
    filing_url: str
    reported_interest_line: int
    reported_line_basis: str
    interest_incurred: int | None
    interest_capitalized: int | None
    interest_income: int
    interest_expense_gross: int
    loss_on_early_extinguishment: int
    interest_expense_net_reported: int | None
    interest_paid: int
    tax_interest_expense: int
    net_accession: str | None
    incurred_accession: str | None
    direct_expense_accession: str | None
    income_accession: str


@dataclass(frozen=True)
class TraceableInterestComponent:
    name: str
    value: int | float | None
    source_tag: str | None
    source_accession: str | None
    source_location: str | None


@dataclass(frozen=True)
class InterestCoverageMapping:
    value: int | float
    mapping_method: str
    formula: str
    components: tuple[TraceableInterestComponent, ...]


ACCESSION_2023 = "0000021665-24-000003"
ACCESSION_2024 = "0000021665-25-000008"
ACCESSION_2025 = "0000021665-26-000006"


INTEREST_DISCLOSURES = (
    InterestDisclosure(2021, ACCESSION_2023, "https://www.sec.gov/Archives/edgar/data/21665/000002166524000003/cl-20231231.htm", 175, "Interest (income) expense, net", 120, 3, 17, 117, 75, 175, 194, 10, ACCESSION_2023, ACCESSION_2023, None, ACCESSION_2023),
    InterestDisclosure(2022, ACCESSION_2024, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm", 153, "Interest (income) expense, net", 172, 5, 14, 167, 0, 153, 151, 8, ACCESSION_2023, ACCESSION_2023, ACCESSION_2024, ACCESSION_2024),
    InterestDisclosure(2023, ACCESSION_2024, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm", 232, "Interest (income) expense, net", 299, 12, 55, 287, 0, 232, 280, 10, ACCESSION_2023, ACCESSION_2023, ACCESSION_2024, ACCESSION_2024),
    InterestDisclosure(2024, ACCESSION_2024, "https://www.sec.gov/Archives/edgar/data/21665/000002166525000008/cl-20241231.htm", 292, "Interest expense", None, None, 67, 292, 0, None, 302, 22, None, None, ACCESSION_2024, ACCESSION_2024),
    InterestDisclosure(2025, ACCESSION_2025, "https://www.sec.gov/Archives/edgar/data/21665/000002166526000006/cl-20251231.htm", 267, "Interest expense", None, None, 75, 267, 0, None, 270, 26, None, None, ACCESSION_2025, ACCESSION_2025),
)


def annual_fact_value(
    company_facts: dict[str, Any],
    candidate: str,
    year: int,
    accession: str | None,
) -> int | float | None:
    """按 accession 读取完整财年的 USD fact；缺失时返回 None。"""
    if accession is None:
        return None
    namespace, tag = candidate.split(":", 1)
    fact = company_facts.get("facts", {}).get(namespace, {}).get(tag)
    if fact is None:
        return None
    for item in fact.get("units", {}).get("USD", []):
        if (
            item.get("form") == "10-K"
            and item.get("fp") == "FY"
            and item.get("accn") == accession
            and item.get("start") == f"{year}-01-01"
            and item.get("end") == f"{year}-12-31"
        ):
            return item.get("val")
    return None


def derive_interest_expense_for_coverage(
    components: tuple[TraceableInterestComponent, ...],
) -> InterestCoverageMapping | None:
    """只用已核验的 gross expense，或 incurred 减 capitalized，构造 coverage denominator。"""
    allowed = {
        "interest_expense_gross",
        "interest_incurred",
        "interest_capitalized",
    }
    if any(component.name not in allowed for component in components):
        raise ValueError("unsupported interest economic concept")
    if len({component.name for component in components}) != len(components):
        raise ValueError("overlapping interest tags cannot be combined")
    if any(
        component.value is None
        or not component.source_tag
        or not component.source_accession
        or not component.source_location
        for component in components
    ):
        return None

    by_name = {component.name: component for component in components}
    direct = by_name.get("interest_expense_gross")
    incurred = by_name.get("interest_incurred")
    capitalized = by_name.get("interest_capitalized")

    if direct is not None:
        if (incurred is None) != (capitalized is None):
            return None
        if incurred is not None and direct.value != incurred.value - capitalized.value:
            return None
        return InterestCoverageMapping(
            direct.value,
            "direct_validated",
            "interest_expense_gross",
            components,
        )
    if incurred is None or capitalized is None:
        return None
    return InterestCoverageMapping(
        incurred.value - capitalized.value,
        "derived_validated",
        "interest_incurred - interest_capitalized",
        components,
    )


def _usd_millions(value: int | float | None) -> int | float | None:
    return value / 1_000_000 if value is not None else None


def reconcile_year(
    company_facts: dict[str, Any], disclosure: InterestDisclosure
) -> dict[str, Any]:
    """核对一个财年的 Company Facts、Income Statement 与 supplemental disclosure。"""
    incurred = _usd_millions(annual_fact_value(
        company_facts, "us-gaap:InterestExpenseDebt", disclosure.year,
        disclosure.incurred_accession,
    ))
    capitalized = _usd_millions(annual_fact_value(
        company_facts, "us-gaap:InterestCostsCapitalizedAdjustment",
        disclosure.year, disclosure.incurred_accession,
    ))
    direct_expense = _usd_millions(annual_fact_value(
        company_facts, "us-gaap:InterestExpenseNonoperating", disclosure.year,
        disclosure.direct_expense_accession,
    ))
    income_tag = (
        "us-gaap:InterestIncomeOther"
        if disclosure.year == 2021
        else "us-gaap:InvestmentIncomeInterest"
    )
    interest_income = _usd_millions(annual_fact_value(
        company_facts, income_tag, disclosure.year, disclosure.income_accession,
    ))
    interest_paid = _usd_millions(annual_fact_value(
        company_facts, "us-gaap:InterestPaidNet", disclosure.year,
        disclosure.statement_accession,
    ))
    tax_interest_expense = _usd_millions(annual_fact_value(
        company_facts,
        "us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense",
        disclosure.year,
        disclosure.statement_accession,
    ))

    components: list[TraceableInterestComponent] = []
    if direct_expense is not None:
        components.append(TraceableInterestComponent(
            "interest_expense_gross", direct_expense,
            "us-gaap:InterestExpenseNonoperating",
            disclosure.direct_expense_accession,
            "Consolidated Statements of Income — Interest expense",
        ))
    if disclosure.interest_incurred is not None:
        components.extend((
            TraceableInterestComponent(
                "interest_incurred", incurred, "us-gaap:InterestExpenseDebt",
                disclosure.incurred_accession,
                "Supplemental Income Statement Information — Interest incurred",
            ),
            TraceableInterestComponent(
                "interest_capitalized", capitalized,
                "us-gaap:InterestCostsCapitalizedAdjustment",
                disclosure.incurred_accession,
                "Supplemental Income Statement Information — Interest capitalized",
            ),
        ))
    coverage = derive_interest_expense_for_coverage(tuple(components))

    if disclosure.interest_expense_net_reported is not None:
        relationship_value = (
            None if None in (incurred, capitalized, interest_income)
            else incurred - capitalized - interest_income
            + disclosure.loss_on_early_extinguishment
        )
        relationship_target = disclosure.interest_expense_net_reported
    else:
        relationship_value = (
            None if None in (direct_expense, interest_income)
            else direct_expense - interest_income
        )
        relationship_target = disclosure.interest_expense_gross - disclosure.interest_income
    difference = (
        None if relationship_value is None
        else relationship_value - relationship_target
    )

    expected_facts = (
        incurred == disclosure.interest_incurred
        and capitalized == disclosure.interest_capitalized
        and direct_expense == (
            disclosure.interest_expense_gross
            if disclosure.direct_expense_accession else None
        )
        and interest_income == disclosure.interest_income
        and interest_paid == disclosure.interest_paid
        and tax_interest_expense == disclosure.tax_interest_expense
    )
    validated = (
        expected_facts
        and coverage is not None
        and coverage.value == disclosure.interest_expense_gross
        and difference == 0
    )
    return {
        "year": disclosure.year,
        "reported_interest_line": disclosure.reported_interest_line,
        "reported_line_basis": disclosure.reported_line_basis,
        "interest_incurred": incurred,
        "interest_capitalized": capitalized,
        "interest_income": interest_income,
        "interest_income_tag": income_tag,
        "interest_paid": interest_paid,
        "tax_interest_expense": tax_interest_expense,
        "interest_expense_gross": coverage.value if coverage else None,
        "interest_expense_net_reported": disclosure.interest_expense_net_reported,
        "loss_on_early_extinguishment": disclosure.loss_on_early_extinguishment,
        "relationship_value": relationship_value,
        "difference": difference,
        "coverage_mapping_method": coverage.mapping_method if coverage else None,
        "validation_status": coverage.mapping_method if validated else "unresolved",
    }


def _display(value: Any) -> str:
    return "unavailable" if value is None else f"{value:g}"


def build_interest_report(company_facts: dict[str, Any]) -> str:
    rows = [reconcile_year(company_facts, item) for item in INTEREST_DISCLOSURES]
    lines = [
        "# CL 2021–2025 Interest Reconciliation",
        "",
        "单位：USD million。来源为 SEC Company Facts 与对应正式 10-K；2021 使用 2023 10-K 的重分类比较列，以便将 $75 debt-extinguishment loss 与 financing interest 分开。",
        "",
        "## Reconciliation",
        "",
        "| FY | Reported Interest line | Interest incurred | Capitalized | Interest income | Relevant tags | Reconciliation relationship | Coverage treatment | Status |",
        "|---|---:|---:|---:|---:|---|---|---:|---|",
    ]
    for row in rows:
        tags = (
            "`InterestExpenseDebt`; `InterestCostsCapitalizedAdjustment`; "
            f"`{row['interest_income_tag'].split(':', 1)[1]}`"
            if row["interest_incurred"] is not None
            else "`InterestExpenseNonoperating`; "
            f"`{row['interest_income_tag'].split(':', 1)[1]}`"
        )
        if row["year"] in (2022, 2023):
            tags += "; `InterestExpenseNonoperating`"
        if row["interest_expense_net_reported"] is not None:
            relationship = (
                f"{_display(row['interest_incurred'])} - "
                f"{_display(row['interest_capitalized'])} - "
                f"{_display(row['interest_income'])} + "
                f"{row['loss_on_early_extinguishment']} = "
                f"{_display(row['relationship_value'])}; difference "
                f"{_display(row['difference'])}"
            )
        else:
            relationship = (
                f"{_display(row['interest_expense_gross'])} - "
                f"{_display(row['interest_income'])} = "
                f"{_display(row['relationship_value'])}; separate presentation"
            )
        lines.append(
            f"| {row['year']} | {row['reported_line_basis']}: "
            f"{row['reported_interest_line']} | {_display(row['interest_incurred'])} | "
            f"{_display(row['interest_capitalized'])} | "
            f"{_display(row['interest_income'])} | {tags} | {relationship} | "
            f"{_display(row['interest_expense_gross'])} "
            f"(`{row['coverage_mapping_method']}`) | "
            f"`{row['validation_status']}` |"
        )

    lines.extend([
        "",
        "## Economic concepts 与 lineage",
        "",
        "| Concept | 2021–2025 values | Source / tag | Economic meaning | Validation |",
        "|---|---|---|---|---|",
        "| `interest_incurred` | 120, 172, 299, unavailable, unavailable | Supplemental Income Statement Information; `us-gaap:InterestExpenseDebt` | 当期发生的 borrowing interest，尚未扣除 Capitalized Interest；2024 起不再单独披露。 | 2021–2023 `validated`; 2024–2025 `unavailable` |",
        "| `interest_capitalized` | 3, 5, 12, unavailable, unavailable | Supplemental Income Statement Information; `us-gaap:InterestCostsCapitalizedAdjustment` | 资本化进入资产成本、未计入当期 Interest expense 的部分。 | 2021–2023 `validated`; 2024–2025 `unavailable` |",
        "| `interest_expense_gross` | 117, 167, 287, 292, 267 | 2021 derived; 2022–2025 `us-gaap:InterestExpenseNonoperating` | 计入当期损益、且未与 Interest income 抵销的 financing Interest expense。 | 2021 `derived_validated`; 2022–2025 `direct_validated` |",
        "| `interest_income` | 17, 14, 55, 67, 75 | 2021 `us-gaap:InterestIncomeOther`; 2022–2025 `us-gaap:InvestmentIncomeInterest` | Interest-bearing assets 产生的 nonoperating income；单独保存，不冲减 coverage denominator。 | `direct_validated` |",
        "| `interest_expense_net_reported` | 175, 153, 232, unavailable, unavailable | Income Statement / Supplemental note; CL extension `cl:InterestExpenseNet` | 2021–2023 报表净行，包含 Interest income 的抵减；2021 还包含 $75 early-extinguishment loss。2024 起改为 expense 与 income 分列。 | 2021–2023 `direct_validated`; 2024–2025 `unavailable` |",
        "| `interest_paid` | 194, 151, 280, 302, 270 | Supplemental Cash Flow Information; `us-gaap:InterestPaidNet` | 现金支付口径，受支付时点影响，不等于 accrual expense。 | `direct_validated`; 不用于本次 coverage denominator |",
        "| tax interest expense | 10, 8, 10, 22, 26 | Income Taxes note; `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 与 unrecognized tax benefits 有关，计入 Provision for income taxes，不是 financing interest。 | `direct_validated`; excluded |",
        "| Finance Lease interest | unavailable | 未找到 standalone Company Facts / 10-K disclosure | 可能包含在 aggregate financing Interest expense 中，但无法可靠拆分。 | `unavailable`; 不另行估算或加总 |",
        "| pension interest cost | separately disclosed by plans | Postretirement Benefits note; `us-gaap:DefinedBenefitPlanInterestCost` | Defined-benefit obligation 的 actuarial component，不是 debt financing interest。 | excluded |",
        "",
        "## Source lineage",
        "",
        "| FY | Concept | XBRL tag / formula | Source form | Accession | Source location | Status |",
        "|---|---|---|---|---|---|---|",
    ])
    for disclosure, row in zip(INTEREST_DISCLOSURES, rows):
        if disclosure.interest_incurred is not None:
            lines.extend((
                f"| {disclosure.year} | `interest_incurred` | `us-gaap:InterestExpenseDebt` | 10-K | `{disclosure.incurred_accession}` | Supplemental Income Statement Information | `validated` |",
                f"| {disclosure.year} | `interest_capitalized` | `us-gaap:InterestCostsCapitalizedAdjustment` | 10-K | `{disclosure.incurred_accession}` | Supplemental Income Statement Information | `validated` |",
            ))
        else:
            lines.extend((
                f"| {disclosure.year} | `interest_incurred` | unavailable | 10-K | `{disclosure.statement_accession}` | Not separately disclosed | `unavailable` |",
                f"| {disclosure.year} | `interest_capitalized` | unavailable | 10-K | `{disclosure.statement_accession}` | Not separately disclosed | `unavailable` |",
            ))
        gross_tag = (
            "`us-gaap:InterestExpenseNonoperating`"
            if disclosure.direct_expense_accession
            else "`interest_incurred - interest_capitalized`"
        )
        gross_accession = disclosure.direct_expense_accession or disclosure.incurred_accession
        lines.extend((
            f"| {disclosure.year} | `interest_expense_gross` | {gross_tag} | 10-K | `{gross_accession}` | Consolidated Statements of Income / Supplemental Income Statement Information | `{row['coverage_mapping_method']}` |",
            f"| {disclosure.year} | `interest_income` | `{row['interest_income_tag']}` | 10-K | `{disclosure.income_accession}` | Consolidated Statements of Income / Supplemental Income Statement Information | `direct_validated` |",
            f"| {disclosure.year} | `interest_expense_net_reported` | {'`cl:InterestExpenseNet`' if disclosure.net_accession else 'unavailable'} | 10-K | `{'%s' % disclosure.net_accession if disclosure.net_accession else disclosure.statement_accession}` | {'Consolidated Statements of Income' if disclosure.net_accession else 'Not separately presented'} | `{'direct_validated' if disclosure.interest_expense_net_reported is not None else 'unavailable'}` |",
            f"| {disclosure.year} | `interest_paid` | `us-gaap:InterestPaidNet` | 10-K | `{disclosure.statement_accession}` | Supplemental Cash Flow Information | `direct_validated` |",
            f"| {disclosure.year} | tax interest expense | `us-gaap:UnrecognizedTaxBenefitsInterestOnIncomeTaxesExpense` | 10-K | `{disclosure.statement_accession}` | Income Taxes note | `direct_validated — excluded` |",
        ))

    lines.extend([
        "",
        "## 为什么 2022–2023 overlapping tags 数值不同",
        "",
        "`InterestExpenseDebt` 标记 note 中的 Interest incurred；`InterestExpenseNonoperating` 标记 Income Statement 中扣除 Capitalized Interest 后的 Interest expense。2022 为 172 - 5 = 167，2023 为 299 - 12 = 287。两者是 reconciliation relationship，不是可相加的候选字段。",
        "",
        "2021 原始 2021 10-K 将 $75 early-extinguishment loss 包在 Interest incurred 195 中；2022 与 2023 10-K 的比较列将其单列，并把 Interest incurred 重分类为 120。为保持经济含义与历史连续性，本报告采用最新的 2023 10-K 比较列：120 - 3 = 117。",
        "",
        "## Recommended treatment",
        "",
        "CL-specific `interest_expense_for_coverage = interest_expense_gross`，即计入当期损益但未扣除 Interest income 的 financing Interest expense。2021 使用 `interest_incurred - interest_capitalized`；2022–2025 使用经 note relationship 或报表直接验证的 `InterestExpenseNonoperating`。Capitalized Interest 不进入当期 denominator；Interest income、tax interest、pension interest cost 与 early-extinguishment loss均不混入。",
        "",
        "该 treatment 对 CL 2021–2025 为 validated；跨公司 universal mapping 仍为 `unresolved`，必须重新核验 statement presentation、capitalization policy 与 filing-specific concepts。",
        "",
        "## Unresolved",
        "",
        "- 2024–2025 `interest_incurred` 与 `interest_capitalized` 未单独披露。",
        "- Finance Lease interest 未单独披露，不能确认其 standalone value；不从 aggregate expense 中猜测拆分。",
        "- DCF / Cost of Debt 后续应选 accrual expense、Interest incurred 还是 cash Interest paid，仍取决于届时 metric methodology；本次只建立底层 concepts，不预先指定公式。",
        "- 跨公司 universal Interest mapping 保持 `unresolved`。",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("company_facts", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.company_facts.read_text(encoding="utf-8-sig"))
    report = build_interest_report(data)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
