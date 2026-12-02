"""Core math for the Autonomy Clock.

One decision rule drives everything:

    Let an agent act without review when the expected cost of its errors
    is lower than the cost of a human review:

        (1 - p) * error_cost < review_cost
        =>  p > 1 - review_cost / error_cost      (the required accuracy)

The clock adds evidence and time to that rule. Accuracy is not assumed, it is
proven: a workflow graduates once the one-sided lower confidence bound on its
observed accuracy (Wilson score interval) clears the required accuracy. Every
supervised run is a labelled example, so supervision produces the evidence for
free. Dividing the runs needed by daily volume gives a graduation date.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# One-sided z values. A fixed table keeps the Python and JavaScript versions
# identical to the last digit.
Z_ONE_SIDED = {0.90: 1.2816, 0.95: 1.6449, 0.99: 2.3263}

MIN_RUNS = 30          # never graduate on less evidence than this
MAX_RUNS = 10_000_000  # search ceiling


@dataclass(frozen=True)
class Workflow:
    """One slice of work an agent could take over.

    Costs are in dollars, times in minutes. ``agent_accuracy`` is the share of
    runs the agent gets right when a reviewer checks it.
    """

    name: str
    daily_volume: float
    handle_minutes: float
    review_minutes: float
    hourly_cost: float
    error_cost: float
    agent_accuracy: float

    def __post_init__(self) -> None:
        if not 0 < self.agent_accuracy < 1:
            raise ValueError("agent_accuracy must be between 0 and 1 (exclusive)")
        if self.daily_volume <= 0:
            raise ValueError("daily_volume must be positive")
        if self.review_minutes > self.handle_minutes:
            raise ValueError("review should not take longer than doing the work")
        if min(self.handle_minutes, self.review_minutes, self.hourly_cost, self.error_cost) < 0:
            raise ValueError("costs and times cannot be negative")

    @property
    def handle_cost(self) -> float:
        return self.handle_minutes / 60 * self.hourly_cost

    @property
    def review_cost(self) -> float:
        return self.review_minutes / 60 * self.hourly_cost


def required_accuracy(review_cost: float, error_cost: float) -> float:
    """Accuracy above which acting alone is cheaper than reviewing."""
    if error_cost <= 0:
        return 0.0
    return max(0.0, 1 - review_cost / error_cost)


def wilson_lower(accuracy: float, n: float, z: float) -> float:
    """One-sided Wilson score lower bound for an observed rate ``accuracy`` over ``n`` runs."""
    if n <= 0:
        return 0.0
    z2 = z * z
    centre = accuracy + z2 / (2 * n)
    margin = z * math.sqrt(accuracy * (1 - accuracy) / n + z2 / (4 * n * n))
    return (centre - margin) / (1 + z2 / n)


def runs_to_graduate(accuracy: float, required: float, confidence: float = 0.95) -> int | None:
    """Smallest number of reviewed runs whose lower bound clears ``required``.

    Returns ``None`` when the agent's accuracy is not above the bar: no amount
    of evidence will ever justify acting alone, so the work stays with a human.
    """
    z = Z_ONE_SIDED[confidence]
    if accuracy <= required:
        return None
    if wilson_lower(accuracy, MIN_RUNS, z) >= required:
        return MIN_RUNS
    lo, hi = MIN_RUNS, MIN_RUNS
    while wilson_lower(accuracy, hi, z) < required:
        lo, hi = hi, hi * 2
        if hi > MAX_RUNS:
            return None
    while hi - lo > 1:  # the bound rises with n, so bisect
        mid = (lo + hi) // 2
        if wilson_lower(accuracy, mid, z) >= required:
            hi = mid
        else:
            lo = mid
    return hi


def rule_of_three(required: float) -> int | None:
    """Zero-error shortcut: n clean runs bound the error rate below 3/n at 95%."""
    if required <= 0:
        return MIN_RUNS
    if required >= 1:
        return None
    return max(MIN_RUNS, math.ceil(3 / (1 - required)))


@dataclass(frozen=True)
class Clock:
    workflow: Workflow
    required_accuracy: float
    runs_needed: int | None
    graduation_day: int | None  # None means: keep a human on it

    @property
    def graduates(self) -> bool:
        return self.graduation_day is not None


def clock(workflow: Workflow, confidence: float = 0.95, supervised_share: float = 1.0) -> Clock:
    """Graduation date for one workflow.

    ``supervised_share`` is the share of the workflow's daily volume routed to
    the agent while every run is still reviewed. Reviewers are the bottleneck,
    so this is usually well below 1, and it sets how fast evidence accrues.
    """
    if not 0 < supervised_share <= 1:
        raise ValueError("supervised_share must be in (0, 1]")
    req = required_accuracy(workflow.review_cost, workflow.error_cost)
    n = runs_to_graduate(workflow.agent_accuracy, req, confidence)
    day = None if n is None else math.ceil(n / (workflow.daily_volume * supervised_share))
    return Clock(workflow, req, n, day)


def days_saved_by(workflow: Workflow, accuracy_gain: float, confidence: float = 0.95,
                  supervised_share: float = 1.0) -> int | None:
    """How many days sooner a workflow graduates if the agent gets ``accuracy_gain`` better.

    This is what a better skill is worth in calendar time. Returns ``None`` if the
    improved agent still never graduates. If only the improved agent graduates,
    the answer is measured against "never" and also returns ``None``.
    """
    from dataclasses import replace

    before = clock(workflow, confidence, supervised_share).graduation_day
    better = replace(workflow, agent_accuracy=min(0.9999, workflow.agent_accuracy + accuracy_gain))
    after = clock(better, confidence, supervised_share).graduation_day
    if before is None or after is None:
        return None
    return before - after
