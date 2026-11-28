# ShopWise — TALK-N-OPS Submission Draft

**Direction:** Evals for deployed agents — evaluate shopping-intelligence tasks against multiple model configurations.

## Problem

Grocery shoppers cannot reliably compare value across pack sizes, identify shrinkflation, or separate useful reviews from suspicious patterns. Teams building shopping agents also need evidence about which model handles these tasks at an acceptable quality and cost.

## What the project does

ShopWise combines a consumer-facing shopping assistant with a task-based evaluation lab. The app includes product discovery, unit-price comparison, review screening, receipt parsing, shopping advice, voice-mode scaffolding, and an evaluation runner with deterministic grading for structured tasks.

## Evaluation method

Tasks contain an input and a held-out expected result. The runner executes the relevant ShopWise agent, records pass rate and latency, and grades the response. Numeric and structured checks are deterministic. Cost is reported only when the configured Nasiko-compatible router returns a cost field; no price-card estimate is substituted. Demo-mode and direct-provider runs are labelled exploratory and are not evidence for a Nasiko cost conclusion.

## Results

**No verified Nasiko Router run is attached yet.** Populate this section from a completed run only:

| Model configuration | Valid tasks | Resolved | Resolved rate | Cost per task | Mean latency |
|---|---:|---:|---:|---:|---:|
| Baseline | — | — | — | — | — |
| Candidate | — | — | — | — | — |

Conclusion: pending real router-backed results.

## Remaining submission items

- Complete and review the full intended domain coverage, including hidden-test separation and task-count disclosure.
- Run at least two configured models through the Nasiko LLM Router and save the report.
- Record a demo of the input-to-report workflow (3 minutes or less).
- Create a pull request or submit the repository, then add its URL.
- Replace the result placeholders above with measured data and note known failures.
