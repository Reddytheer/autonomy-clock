"""Command line: python -m autonomy_clock [scenario]"""

from __future__ import annotations

import argparse

from .deal import Terms, design_deal, portfolio_revenue
from .scenarios import load_portfolio, load_workflows


def main() -> None:
    p = argparse.ArgumentParser(description="Graduation dates and deal terms for an agent deployment.")
    p.add_argument("scenario", nargs="?", default="accounts_payable")
    p.add_argument("--confidence", type=float, default=0.95, choices=[0.90, 0.95, 0.99])
    p.add_argument("--supervised-share", type=float, default=0.25,
                   help="share of volume routed to the agent while every run is reviewed")
    p.add_argument("--portfolio", action="store_true", help="print the 12-month revenue curve for the sample book")
    args = p.parse_args()
    terms = Terms(confidence=args.confidence, supervised_share=args.supervised_share)

    if args.portfolio:
        rev = portfolio_revenue(load_portfolio(), 12, terms)
        print("Month  Revenue")
        for i, r in enumerate(rev, 1):
            print(f"{i:>5}  ${r:>11,.0f}")
        return

    deal = design_deal(load_workflows(args.scenario), terms)
    print(f"\nScenario: {args.scenario}  (confidence {args.confidence:.0%})\n")
    print(f"{'Workflow':<34}{'Needs':>8}{'Runs':>10}{'Graduates':>12}")
    for c in deal.clocks:
        runs = f"{c.runs_needed:,}" if c.runs_needed else "-"
        day = f"day {c.graduation_day}" if c.graduates else "stays human"
        print(f"{c.workflow.name:<34}{c.required_accuracy:>8.1%}{runs:>10}{day:>12}")
    print(f"\nPilot: {deal.pilot_days} days   Contract: {deal.contract_months} months")
    print("Success criteria:")
    for s in deal.success_criteria:
        print(f"  - {s}")
    print("Expansion path:")
    for s in deal.expansion:
        print(f"  day {s.day:>4}: {s.workflow} goes autonomous -> ${s.monthly_revenue_after:,.0f}/month")
    print(f"\nRevenue month one ${deal.revenue_month_one:,.0f} -> steady state ${deal.revenue_steady_state:,.0f}/month")
    print(f"Customer net value at steady state: ${deal.customer_net_value_steady_state:,.0f}/month")


if __name__ == "__main__":
    main()
