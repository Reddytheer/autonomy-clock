"""Turn a set of clocks into commercial terms, and a book of accounts into a revenue curve.

The same decision rule that grants autonomy also answers the commercial questions:

* Pilot length and success criteria: how long until enough volume graduates, and
  the evidence each workflow must show.
* Contract length: long enough to cover the last graduation.
* Pricing: a share of the labor the customer no longer spends, paid per action,
  with an autonomous action priced higher than a supervised one.
* Expansion path: each graduation is a dated step up in revenue. While a
  workflow is supervised, reviewers cap how much volume the agent can take
  (``supervised_share``). Once it graduates, the cap lifts and the price per
  action rises, so trust and revenue grow on the same schedule.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .core import Clock, Workflow, clock

DAYS_PER_MONTH = 30


@dataclass(frozen=True)
class Terms:
    """Commercial assumptions. Defaults are illustrative, not anyone's real pricing."""

    value_share: float = 0.30          # share of saved labor charged per action
    platform_fee: float = 5_000.0      # per month
    supervised_share: float = 0.25     # share of volume routed to the agent while every run is reviewed
    pilot_coverage: float = 0.50       # share of volume that should run autonomously by pilot end
    pilot_step_days: int = 14          # pilots are sized in two-week blocks
    pilot_max_days: int = 90
    confidence: float = 0.95


def price_autonomous(w: Workflow, terms: Terms) -> float:
    return terms.value_share * w.handle_cost


def price_supervised(w: Workflow, terms: Terms) -> float:
    return terms.value_share * max(0.0, w.handle_cost - w.review_cost)


@dataclass(frozen=True)
class Step:
    day: int
    workflow: str
    monthly_revenue_after: float


@dataclass
class Deal:
    clocks: list[Clock]
    pilot_days: int
    pilot_target_met: bool
    success_criteria: list[str]
    contract_months: int
    stays_human: list[str]
    expansion: list[Step] = field(default_factory=list)
    revenue_month_one: float = 0.0
    revenue_steady_state: float = 0.0
    customer_net_value_steady_state: float = 0.0


def monthly_revenue(clocks: list[Clock], autonomous: set[str], terms: Terms) -> float:
    total = terms.platform_fee
    for c in clocks:
        w = c.workflow
        if w.name in autonomous:
            total += w.daily_volume * DAYS_PER_MONTH * price_autonomous(w, terms)
        else:
            total += w.daily_volume * terms.supervised_share * DAYS_PER_MONTH * price_supervised(w, terms)
    return total


def customer_net_value(clocks: list[Clock], autonomous: set[str], terms: Terms) -> float:
    """Monthly labor saved, minus expected error cost, minus what the customer pays."""
    saved = 0.0
    for c in clocks:
        w = c.workflow
        runs = w.daily_volume * DAYS_PER_MONTH
        if w.name in autonomous:
            saved += runs * (w.handle_cost - (1 - w.agent_accuracy) * w.error_cost)
        else:
            saved += runs * terms.supervised_share * (w.handle_cost - w.review_cost)
    return saved - monthly_revenue(clocks, autonomous, terms)


def design_deal(workflows: list[Workflow], terms: Terms = Terms()) -> Deal:
    clocks = [clock(w, terms.confidence, terms.supervised_share) for w in workflows]
    graduating = sorted((c for c in clocks if c.graduates), key=lambda c: c.graduation_day)
    total_volume = sum(w.daily_volume for w in workflows)

    # Pilot: the day graduated workflows first cover the target share of volume.
    target_day = None
    covered = 0.0
    for c in graduating:
        covered += c.workflow.daily_volume
        if covered / total_volume >= terms.pilot_coverage:
            target_day = c.graduation_day
            break
    anchor = target_day if target_day is not None else (graduating[0].graduation_day if graduating else 30)
    pilot_days = max(terms.pilot_step_days, math.ceil(anchor / terms.pilot_step_days) * terms.pilot_step_days)
    pilot_days = min(pilot_days, terms.pilot_max_days)
    target_met = target_day is not None and target_day <= pilot_days

    criteria = []
    for c in graduating:
        if c.graduation_day <= pilot_days:
            criteria.append(
                f"{c.workflow.name}: accuracy lower bound at or above {c.required_accuracy:.1%} "
                f"over at least {c.runs_needed:,} reviewed runs (about day {c.graduation_day})"
            )
    autonomous_share = sum(c.workflow.daily_volume for c in graduating if c.graduation_day <= pilot_days) / total_volume
    criteria.append(f"Share of volume running autonomously at pilot end: {autonomous_share:.0%}")

    last_day = graduating[-1].graduation_day if graduating else 0
    contract_months = 12 if last_day <= 180 else 24

    steps = []
    done: set[str] = set()
    for c in graduating:
        done.add(c.workflow.name)
        steps.append(Step(c.graduation_day, c.workflow.name, monthly_revenue(clocks, set(done), terms)))

    all_grad = {c.workflow.name for c in graduating}
    return Deal(
        clocks=clocks,
        pilot_days=pilot_days,
        pilot_target_met=target_met,
        success_criteria=criteria,
        contract_months=contract_months,
        stays_human=[c.workflow.name for c in clocks if not c.graduates],
        expansion=steps,
        revenue_month_one=monthly_revenue(clocks, set(), terms),
        revenue_steady_state=monthly_revenue(clocks, all_grad, terms),
        customer_net_value_steady_state=customer_net_value(clocks, all_grad, terms),
    )


@dataclass(frozen=True)
class Account:
    name: str
    start_day: int
    workflows: tuple[Workflow, ...]


def portfolio_revenue(
    accounts: list[Account], months: int = 12, terms: Terms = Terms(), graduate: bool = True
) -> list[float]:
    """Revenue per month across a book of accounts. Each graduation is a step up.

    With ``graduate=False`` nothing ever graduates, which isolates how much of the
    curve comes from earned autonomy rather than from new accounts.
    """
    out = [0.0] * months
    for a in accounts:
        clocks = [clock(w, terms.confidence, terms.supervised_share) for w in a.workflows]
        for day in range(months * DAYS_PER_MONTH):
            age = day - a.start_day
            if age < 0:
                continue
            m = day // DAYS_PER_MONTH
            if age == 0 or day % DAYS_PER_MONTH == 0:
                out[m] += terms.platform_fee
            for c in clocks:
                w = c.workflow
                if graduate and c.graduates and age >= c.graduation_day:
                    out[m] += w.daily_volume * price_autonomous(w, terms)
                else:
                    out[m] += w.daily_volume * terms.supervised_share * price_supervised(w, terms)
    return out
