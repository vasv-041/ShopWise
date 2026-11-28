# Buildathon Readiness

## Brief and project fit

- Event: TALK-N-OPS AI-BUILDATHON, Nasiko, Bengaluru, 28 November 2026.
- Project direction: Evals for deployed agents, using grocery shopping intelligence as the task domain.
- Product: ShopWise app plus model comparison/evaluation lab.
- Problem-statement submission items: repository or pull request (PR preferred), measured results from real work, demo video (3 minutes or less), and a one-page methods/trust/limitations summary.
- The problem-statement PDF specifies router-attributed costs, trustworthy grading, and honest task counts. It does not authorize claims based on estimates or demo-mode results.

## In the workspace

- FastAPI backend with comparison, advisor, receipt, evaluation, dashboard, and voice routes.
- Next.js frontend with shopping, analytics, and evaluation views.
- Deterministic grading modules and 41 JSON task files containing 51 tasks: 45 unit-math, 2 shrinkflation, 2 receipt OCR, and 2 review-screening. Recommendation tasks are not present yet.
- Optional OpenAI-compatible Nasiko Router configuration through `NASIKO_LLM_ROUTER_URL` and `NASIKO_LLM_ROUTER_API_KEY`.
- Minimal A2A `message/send` contract and agent card in the FastAPI service, plus a Nasiko deployment package in `nasiko-agent/`.
- Eval reports no longer estimate cost from a hardcoded pricing table. Missing router cost stays unavailable, and the UI avoids claiming production readiness.
- Submission draft has placeholders rather than invented model results.

## Still pending outside or dependent on credentials

- Set up the Nasiko server, router endpoint, and at least two priced model configurations.
- Confirm the exact router URL/auth scheme and model names from the running Nasiko setup.
- Run the dataset through the router; check that router responses expose actual cost in `usage.cost` or `usage.cost_usd`. If not, retrieve cost from Nasiko's usage/reporting API before reporting it.
- Expand the narrow task coverage or accurately scope it (the current 51 tasks contain only two examples each for shrinkflation, receipt OCR, and review screening).
- Review grading thresholds, task leakage, failure categories, and repeatability; record known failures.
- Produce the final results report, demo video, repository/PR URL, and one-page methods summary.

## Submission checklist

- [ ] Real router-backed run using two or more model configurations
- [ ] Results table populated from the saved run, including task count and cost source
- [ ] One-page methods and limitations section finalized in `SUBMISSION.md`
- [ ] Demo video recorded (maximum 3 minutes)
- [ ] Repository or pull request submitted

## References

- [TALK-N-OPS Luma event](https://luma.com/nasiko-kn7b)
- [Nasiko repository](https://github.com/Nasiko-Labs/nasiko)
- [Nasiko Quickstart guide](https://gelatinous-ringer-b89.notion.site/Nasiko-Quickstart-Guide-91491ccef93f4ff9b85ab07aa8ad6256)
