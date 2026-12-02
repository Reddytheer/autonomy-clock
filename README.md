# Autonomy Clock

**When can an AI agent act alone, and what does that mean for the deal?**

Most enterprise agent pilots stall on one question that rarely gets a straight answer: *when is the agent allowed to act without a person checking it?* This repo answers it with a date, and then uses the same date to design the commercial side of a deployment: the pilot, the success criteria, the contract, the price and the expansion path.

**Live demo:** https://reddytheer.github.io/autonomy-clock/

![Graduation timeline](docs/clock.png)

## The idea in three steps

**1. Autonomy is a price, not a percentage.** Let the agent act alone when its expected error cost is lower than the cost of a human review:

```
(1 - accuracy) × cost of an error  <  cost of a human review
                     =>  required accuracy = 1 - review cost / error cost
```

A $4 review guarding a $400 mistake needs 99% accuracy. The same $4 review guarding a $40 mistake needs only 90%. This rule is well known (see [The threshold is a price, not a percentage](https://towardsdatascience.com/the-threshold-is-a-price-not-a-percentage/) and AWS on [graduated autonomy](https://aws.amazon.com/blogs/architecture/closing-the-ai-agent-trust-gap-with-graduated-autonomy/)). The rest of this repo is what you can build on top of it.

**2. Accuracy is proven, not assumed.** While a workflow is supervised, every reviewed run is a labelled example, so supervision produces the evidence for free. A workflow *graduates* when the one-sided 95% lower bound on its reviewed accuracy (Wilson score interval) clears the required accuracy. The intuition is the rule of three: 300 clean runs in a row let you claim an error rate under 1%.

**3. Evidence over time is a date.** Divide the runs needed by the volume routed to the agent while it is reviewed, and you get a graduation day. If the agent's accuracy is not above the bar, no amount of evidence helps, and the workflow **stays with a human by design**. The rule that grants autonomy also tells you what never to automate.

## From the clock to the deal

| Commercial question | How the clock answers it |
| --- | --- |
| Who to sell to first | Accounts whose work graduates fastest: high volume, low cost of error |
| How long the pilot is | Until enough volume graduates (default 50%), in two-week blocks |
| What success means | Per workflow: the accuracy bar and the number of reviewed runs, signed before the build |
| How long the contract is | Long enough to cover the last graduation (12 or 24 months) |
| How to price | A share of the labor saved, per action; an autonomous action is priced above a supervised one |
| How the account expands | Each graduation lifts the review bottleneck and the price: a dated step up in revenue |

Across a book of accounts, this turns expansion into a schedule. In the sample book of eight synthetic accounts, about **65% of month-12 revenue comes from workflows that earned autonomy**, revenue that would not exist if nothing graduated. Every point of accuracy a better model or skill adds pulls that revenue forward.

![Revenue staircase](docs/book.png)

## Example: accounts payable

Synthetic numbers: a $60/hour team, 25% of volume routed to the agent while reviewed, 95% confidence.

| Workflow | Needs | Reviewed runs | Graduates |
| --- | --- | --- | --- |
| Invoices under $1K | 95.0% | 105 | day 7 |
| Invoices $1K to $10K | 99.0% | 547 | day 88 |
| Invoices over $10K | 99.9% | never at 99.7% | stays human |

Pilot: 14 days, ending with 67% of volume autonomous. Revenue per account grows from about $6.1K to $10.7K a month as workflows graduate, and the customer still keeps about $6.2K a month after paying and after expected error costs.

## Run it

The web page is a single file with no dependencies: open `docs/index.html` in a browser.

The Python library has no dependencies beyond the standard library:

```bash
python -m autonomy_clock accounts_payable          # clock and deal terms for one scenario
python -m autonomy_clock sales_ops --confidence 0.99
python -m autonomy_clock --portfolio               # 12-month revenue for the sample book
python -m pytest                                   # 22 tests
```

```python
from autonomy_clock import Workflow, clock, design_deal

w = Workflow("Invoices $1K to $10K", daily_volume=25, handle_minutes=10, review_minutes=4,
             hourly_cost=60, error_cost=400, agent_accuracy=0.997)
clock(w, supervised_share=0.25).graduation_day   # 88
```

The page and the library implement the same math. `tools/parity_check.js` and `tools/parity_check.py` check that they agree across every scenario, confidence level and routing share.

## Layout

```
autonomy_clock/core.py      required accuracy, Wilson bound, runs and days to graduate
autonomy_clock/deal.py      pilot, success criteria, contract, pricing, expansion, portfolio revenue
scenarios/scenarios.json    four synthetic scenarios and an eight-account book
docs/index.html             the interactive page (GitHub Pages serves /docs)
tests/                      unit tests and golden numbers
tools/                      JS/Python parity check
```

## Limits, stated plainly

- Accuracy is treated as stable. Real agents drift, so graduation should be re-checked on a rolling window and revoked when the bound drops.
- Errors are priced by their average cost. Tail risk (one catastrophic error) deserves its own cap, which is why the highest tiers usually stay human.
- Projected dates assume the agent's observed accuracy holds while evidence accrues. In practice the clock is re-run on actual reviewed outcomes.
- All numbers here are synthetic and illustrative. No real company, customer or pricing data is used.

## Related work

This is the commercial companion to my other agent reliability repos: [staged-agent-pipeline](https://github.com/Reddytheer/staged-agent-pipeline) (per-field confidence gates), [autonomy-ladder](https://github.com/Reddytheer/autonomy-ladder), [reliability-harness](https://github.com/Reddytheer/reliability-harness) and [judge-check](https://github.com/Reddytheer/judge-check). Those decide *whether* an output can be trusted. This one decides *when* a workflow has earned trust, and what that is worth.

Built by [Theertha Yalagiri](https://github.com/Reddytheer). MIT licensed.
