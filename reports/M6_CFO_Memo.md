# NIGHTOWL AI --- CFO Decision Memo

**Subject:** Economics of 00:00--03:59 IST orders and free-delivery
experiment\
**Analysis window:** 28 September 2026--22 November 2026\
**Prepared:** 27 December 2026\
**Audience:** Chief Financial Officer and business leadership

## Executive decision

**Do not scale blanket free delivery for the midnight window.** Night
demand is meaningful, but the current night operation is
contribution-negative after the applicable night-store fixed costs. The
free-delivery experiment increased night order frequency, but reduced
contribution per assigned customer. The recommended decision is to
protect profitable demand, diagnose city-level cost drivers, and run
only tightly controlled, targeted experiments before expanding night
operations.

## What the data says

### 1. Night demand is real, but currently loss-making

Since launch, the cleaned delivered-order dataset contains **173,726
delivered orders**. Of these, **29,343** were placed during the defined
night window (00:00--03:59 IST), representing **16.89%** of delivered
orders.

  -----------------------------------------------------------------------
  Metric                                  Night                       Day
  ------------------- ------------------------- -------------------------
  Delivered orders                       29,343                   144,383

  Net revenue                     ₹32,52,733.92           ₹1,97,33,356.86

  Contribution after         **--₹7,15,361.08**       **₹1,36,96,405.86**
  applicable store                              
  costs                                         

  Contribution per                 **--₹24.38**                **₹94.86**
  order                                         

  Contribution margin                  --21.99%                    69.41%
  -----------------------------------------------------------------------

Night orders are not automatically bad customers or bad demand. The
evidence says that the current cost-to-serve and revenue structure does
not support the night operating model as configured.

### 2. Performance differs materially by city

Night contribution per order is negative in all four analysed cities,
but the severity differs:

  City          Night orders   Contribution per night order
  ----------- -------------- ------------------------------
  Bengaluru           10,070                        --₹4.70
  Mumbai               8,973                       --₹12.35
  Gurugram             5,239                       --₹53.52
  Hyderabad            5,061                       --₹54.69

Bengaluru is closest to break-even and should be the first candidate for
a carefully controlled optimisation test. Gurugram and Hyderabad require
deeper cost and operating-model diagnosis before any growth-led
expansion.

### 3. Free delivery increased orders, but weakened customer economics

The customer-level experiment included all **42,000 assigned
customers**, including customers with zero night orders.

  Metric                                   Control   Free delivery
  -------------------------------------- --------- ---------------
  Assigned customers                        20,902          21,098
  Night orders                              13,589          15,754
  Night orders per assigned customer        0.6501          0.7467
  Night GMV per assigned customer          ₹308.51         ₹355.09
  Net revenue per assigned customer         ₹80.68          ₹74.24
  Contribution per assigned customer\*      ₹38.43          ₹25.70

The treatment produced a **14.85% increase in night orders per assigned
customer**. However, contribution per assigned customer fell by **₹12.72
(33.11%)**. The order-frequency lift was statistically significant; the
contribution decline was also statistically significant in the reported
customer-level tests. Night conversion itself did not show a
statistically significant increase.

\*Experiment contribution is measured before shared fixed night-store
costs. It should not be directly compared with the fully loaded night
contribution in the unit-economics table.

## Recommended actions

1.  **Pause blanket free-delivery expansion** in the 00:00--03:59
    window. Do not use order lift as the sole success metric.
2.  **Prioritise Bengaluru for a controlled pilot**, because its night
    contribution per order is closest to break-even. Set a pre-agreed
    contribution guardrail and a control group.
3.  **Diagnose Gurugram and Hyderabad**: review rider cost by hour,
    delivery distance, order density, basket economics, refunds, and
    store utilisation before increasing demand.
4.  **Test targeted incentives, not universal discounts**: restrict
    eligibility by customer cohort, basket threshold, delivery radius,
    or specific low-cost time slots. Evaluate incremental contribution,
    not just GMV or orders.
5.  **Reconcile fixed-cost allocation and capacity**: retain the full
    cost of every night-enabled store-night in the operating P&L,
    including zero-order store-nights if they occur.
6.  **Review weekly** using contribution per order, contribution per
    assigned customer, refund rate, on-time delivery, repeat behaviour,
    and rider cost per order.

## Decision gates before scaling

A night-market expansion should proceed only when a controlled pilot
demonstrates: - positive incremental contribution after variable costs
and a transparent allocation of relevant fixed night-store costs; - no
material deterioration in refund rate or delivery reliability; - repeat
behaviour that persists beyond the incentive period; - a statistically
credible improvement against a contemporaneous control group; and -
city/time-slot economics that remain viable under realistic demand and
rider-cost assumptions.

## Risks and analytical notes

-   The night definition is 00:00--03:59 IST; the analysis uses cleaned
    delivered orders and linked refunds.
-   The experiment comparison assumes assignment was randomised;
    observed city balance was not statistically different in the
    reported check.
-   Experiment contribution is before shared fixed night-store costs,
    while the operating night contribution includes the applicable fixed
    store cost. These are different measurement bases.
-   Refund GMV was linked to original orders and treated as a negative
    goods-GMV adjustment in the economics calculation. Original delivery
    fees were retained because a separate delivery-fee refund adjustment
    was not available.
-   The results describe the supplied historical dataset; they do not
    guarantee future performance.

## Final CFO recommendation

**Maintain night operations selectively, do not scale blanket free
delivery, and move to city- and time-slot-level contribution
optimisation.** Start with a controlled Bengaluru pilot, diagnose the
weaker city economics, and require positive incremental contribution
before expansion.

------------------------------------------------------------------------

*NIGHTOWL AI \| Beyond Orders. Into Midnight Profit.*
