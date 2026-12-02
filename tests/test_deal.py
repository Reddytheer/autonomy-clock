import pytest

from autonomy_clock import Terms, design_deal, load_portfolio, load_workflows, portfolio_revenue
from autonomy_clock.deal import price_autonomous, price_supervised


@pytest.fixture
def ap():
    return load_workflows("accounts_payable")


def test_golden_accounts_payable_numbers(ap):
    # These numbers are quoted in the README and must match the web page.
    deal = design_deal(ap)
    days = [c.graduation_day for c in deal.clocks]
    assert days == [7, 88, None]
    assert [c.runs_needed for c in deal.clocks] == [105, 547, None]
    assert deal.pilot_days == 14
    assert deal.contract_months == 12
    assert deal.stays_human == ["Invoices over $10K"]
    assert round(deal.revenue_month_one) == 6058
    assert round(deal.revenue_steady_state) == 10670


def test_pilot_is_sized_in_two_week_blocks(ap):
    deal = design_deal(ap)
    assert deal.pilot_days % 14 == 0
    assert deal.pilot_target_met


def test_autonomous_actions_price_above_supervised(ap):
    t = Terms()
    for w in ap:
        assert price_autonomous(w, t) > price_supervised(w, t)


def test_expansion_steps_are_dated_and_revenue_only_rises(ap):
    deal = design_deal(ap)
    days = [s.day for s in deal.expansion]
    revenue = [deal.revenue_month_one] + [s.monthly_revenue_after for s in deal.expansion]
    assert days == sorted(days)
    assert revenue == sorted(revenue)


def test_customer_still_comes_out_ahead_after_paying(ap):
    assert design_deal(ap).customer_net_value_steady_state > 0


def test_every_sample_scenario_produces_a_deal():
    for name in ("accounts_payable", "sales_ops", "support_refunds", "vendor_compliance"):
        deal = design_deal(load_workflows(name))
        assert deal.success_criteria
        assert deal.revenue_steady_state >= deal.revenue_month_one


def test_graduation_drives_most_of_the_portfolio_curve():
    book = load_portfolio()
    with_trust = portfolio_revenue(book, 12)
    without = portfolio_revenue(book, 12, graduate=False)
    assert all(a >= b for a, b in zip(with_trust, without))
    assert with_trust[-1] > 2 * without[-1]


def test_unknown_scenario_is_a_clear_error():
    with pytest.raises(KeyError):
        load_workflows("nope")
