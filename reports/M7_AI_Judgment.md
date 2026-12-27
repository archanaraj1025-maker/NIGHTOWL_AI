# NIGHTOWL AI --- AI Judgment & Business Recommendation

**Decision question:** Should the business grow midnight orders using
free delivery?\
**Night window:** 00:00--03:59 IST\
**Analysis window:** 28 September 2026--22 November 2026

## 1. AI-assisted judgment

**Judgment: CAUTION --- do not scale blanket free delivery.**

The data shows a clear distinction between demand growth and profitable
growth. Free delivery increased night-order frequency, but the increase
did not translate into better customer-level contribution. At the
operating level, the night window is contribution-negative after
applicable night-store costs. Therefore, an order-growth strategy
without contribution guardrails is likely to buy volume at the expense
of economics.

This is a decision-support conclusion based on the supplied data, not an
autonomous decision or a claim that every night customer or every city
is unprofitable.

## 2. Evidence used

### Operating economics

-   Night delivered orders: **29,343**.
-   Night share of since-launch delivered orders: **16.89%**.
-   Night contribution after applicable store costs: **--₹7,15,361.08**.
-   Night contribution per order: **--₹24.38**.
-   Day contribution per order: **₹94.86**.
-   Night contribution per order by city: Bengaluru **--₹4.70**, Mumbai
    **--₹12.35**, Gurugram **--₹53.52**, Hyderabad **--₹54.69**.

### Experiment evidence

The experiment includes all 42,000 assigned customers, including those
who placed no night orders. - Night orders per assigned customer rose
from **0.6501** in control to **0.7467** under free delivery
(**+14.85%**). - Night GMV per assigned customer rose from **₹308.51**
to **₹355.09**. - Net revenue per assigned customer fell from **₹80.68**
to **₹74.24**. - Contribution per assigned customer fell from **₹38.43**
to **₹25.70** (**--33.11%**). - The reported test for order frequency
was statistically significant. The reported customer-level contribution
difference was also statistically significant. - Night conversion
increased by approximately **0.35 percentage points**, but that
difference was not statistically significant.

**Important basis distinction:** experiment contribution is before
shared fixed night-store costs. Fully loaded operating night
contribution includes the applicable night-store fixed cost. These
metrics answer different questions and must not be mixed.

## 3. What the evidence means

1.  **Demand exists:** approximately one in six since-launch delivered
    orders falls in the night window.
2.  **Demand is not the same as profit:** current night contribution is
    negative after the relevant store costs.
3.  **Free delivery changes behaviour:** it increases night order
    frequency and GMV per assigned customer.
4.  **The incentive weakens economics:** net revenue and contribution
    per assigned customer are lower in the treatment group.
5.  **City conditions matter:** Bengaluru is relatively close to
    break-even, while Gurugram and Hyderabad have substantially more
    negative contribution per order.

## 4. Recommended business action

### A. Stop blanket incentive expansion

Do not expand free delivery to all night customers. The experiment does
not support the claim that the extra orders create incremental
contribution.

### B. Run a targeted Bengaluru pilot

Use Bengaluru as the first optimisation test because its observed night
contribution per order is closest to zero. Keep a contemporaneous
control group and define the success metric before launch.

### C. Diagnose Gurugram and Hyderabad

Before attempting demand stimulation, investigate rider cost, delivery
radius, order density, basket size, refund behaviour, and store
utilisation. Consider restricting the operating footprint or time slots
only after validating the underlying costs and service implications.

### D. Optimise for contribution, not order count

Evaluate each experiment using: - incremental contribution per assigned
customer; - contribution per delivered order after relevant costs; - net
revenue per assigned customer; - refund rate; - on-time delivery; -
repeat orders after incentives end; and - fixed night-store cost per
operating night/store.

## 5. Suggested experiment design

1.  Select a city and a narrow night time-slot based on observed
    economics.
2.  Randomly assign eligible customers to control and one targeted
    incentive treatment.
3.  Keep eligibility rules, treatment duration, and measurement window
    fixed.
4.  Include every assigned customer in the analysis, even if they place
    zero orders.
5.  Use customer-level outcomes and report confidence intervals and
    statistical tests.
6.  Measure contribution after variable costs and separately show the
    fixed night-store cost impact.
7.  Do not declare success from GMV, conversion, or order lift alone.

## 6. Guardrails and monitoring

  -----------------------------------------------------------------------
  Area                                Guardrail
  ----------------------------------- -----------------------------------
  Profitability                       Incremental contribution must be
                                      positive against control

  Customer economics                  Contribution per assigned customer
                                      must not decline

  Service                             On-time delivery must not
                                      materially deteriorate

  Quality                             Refund rate must not materially
                                      increase

  Retention                           Repeat behaviour should persist
                                      after incentives stop

  Cost control                        Include rider, packaging, and
                                      applicable store-night costs
  -----------------------------------------------------------------------

Thresholds should be agreed by the business before the pilot; they
should not be chosen after seeing the result.

## 7. Confidence, limitations, and human oversight

**Confidence: Moderate for the direction of the recommendation; limited
for forecasting future results.**

The recommendation is supported by reconciled historical orders, unit
economics, city-level results, and customer-level experiment analysis.
However: - the experiment interpretation assumes random assignment; -
experiment contribution excludes shared fixed night-store costs; - the
available refund adjustment did not separately reverse delivery fees; -
historical results may change with seasonality, capacity, pricing, and
rider availability; and - this analysis does not establish the causal
reason why some cities have weaker economics.

A business owner should review operational constraints and approve any
pilot. The AI-supported analysis should inform, not replace, financial
and operational accountability.

## Final judgment

**Do not scale midnight free delivery as a blanket growth lever.**
Preserve the night customer opportunity, but pursue profitable growth
through targeted city/time-slot pilots, cost-to-serve improvements, and
contribution-based decision gates.

------------------------------------------------------------------------

*NIGHTOWL AI \| Beyond Orders. Into Midnight Profit.*
