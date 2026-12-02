import math

import pytest

from autonomy_clock import Workflow, clock, required_accuracy, rule_of_three, runs_to_graduate, wilson_lower
from autonomy_clock.core import MIN_RUNS, Z_ONE_SIDED, days_saved_by


def wf(**kw):
    base = dict(name="w", daily_volume=50, handle_minutes=10, review_minutes=4,
                hourly_cost=60, error_cost=400, agent_accuracy=0.997)
    base.update(kw)
    return Workflow(**base)


def test_required_accuracy_is_one_minus_cost_ratio():
    assert required_accuracy(4, 400) == pytest.approx(0.99)
    assert required_accuracy(4, 40) == pytest.approx(0.90)


def test_error_cheaper_than_review_means_no_bar():
    assert required_accuracy(10, 5) == 0.0


def test_wilson_lower_bound_sits_below_observed_and_rises_with_evidence():
    z = Z_ONE_SIDED[0.95]
    bounds = [wilson_lower(0.98, n, z) for n in (30, 100, 1_000, 10_000)]
    assert all(b < 0.98 for b in bounds)
    assert bounds == sorted(bounds)
    assert bounds[-1] > 0.977


def test_runs_to_graduate_is_the_smallest_sufficient_n():
    z = Z_ONE_SIDED[0.95]
    n = runs_to_graduate(0.997, 0.99)
    assert wilson_lower(0.997, n, z) >= 0.99
    assert wilson_lower(0.997, n - 1, z) < 0.99


def test_never_graduates_when_accuracy_is_not_above_the_bar():
    assert runs_to_graduate(0.997, 0.999) is None
    assert runs_to_graduate(0.99, 0.99) is None


def test_easy_workflows_still_need_minimum_evidence():
    assert runs_to_graduate(0.99, 0.0) == MIN_RUNS


def test_higher_confidence_needs_more_runs():
    assert runs_to_graduate(0.997, 0.99, 0.99) > runs_to_graduate(0.997, 0.99, 0.95) > runs_to_graduate(0.997, 0.99, 0.90)


def test_rule_of_three():
    assert rule_of_three(0.99) == 300
    assert rule_of_three(0.999) == 3000
    assert rule_of_three(1.0) is None


def test_clock_dates_scale_with_routed_volume():
    full = clock(wf(), supervised_share=1.0)
    quarter = clock(wf(), supervised_share=0.25)
    assert full.runs_needed == quarter.runs_needed
    assert quarter.graduation_day == math.ceil(full.runs_needed / (50 * 0.25))


def test_high_stakes_work_stays_human():
    c = clock(wf(error_cost=4000, review_minutes=4))
    assert not c.graduates and c.graduation_day is None


def test_better_accuracy_means_earlier_graduation():
    saved = days_saved_by(wf(), 0.001, supervised_share=0.25)
    assert saved is not None and saved > 0


@pytest.mark.parametrize("bad", [dict(agent_accuracy=1.0), dict(daily_volume=0), dict(review_minutes=20)])
def test_invalid_inputs_are_rejected(bad):
    with pytest.raises(ValueError):
        wf(**bad)
