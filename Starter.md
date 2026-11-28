## **ShopWise — AI shopping intelligence**

[Rising grocery costs push Americans to rethink how they shop](https://images.openai.com/static-rsc-4/t_SmTsXomeBTpGAUyrw1KiLNLMBTnRAgOszA5XhLXDbQy21e0ujfVOTqUHUl0_iW_uTIv8PTH2NIey2NH7GHmNTGMqFi-7TfU_nxQ9CVakLigviCZ1vNZYgqCZUwdUf9AWGwobWF3hqRJ5GShRcqoPTsbg4ZI61dWu6qb-nfw8E?purpose=inline)



[eezly](https://images.openai.com/static-rsc-4/PHO-S5KtdLfy9nL0GhzDXADZxYHq7hnPkd5ZG4mXFT81CEUpRNFI6_jpuGzRVy1Nkf6DGOZcMylA3So90h3EkaEsn4ZQDsSdeDJInXdxi4hmrx-HtvC6SupFMcS4EdqJ56YwJmQCOUilP_f5fvHGiH2XI2zUtvu2Kjm13kaEIFk?purpose=inline)



[Financial Anxiety Is on the Rise. Here's How To Help Your Team.](https://images.openai.com/static-rsc-4/UOdGHpwsJCIBFZcZJmDkt9ykaisqNwYBfmM7QEHoC3UuOL3t_GRQijgy7azZacCHzQtBFebwo8lBWte9--AVBaPVuq_MK8qimDVdTBHtp3FFSYi1xQ-lAjBUlBQjGwBJ1ritzDhYOe6kD0YaECigx-VTCWF5b5OflK_sqoHaTK8?purpose=inline)






This is your original shopping concept, but with a different central objective.



**Problem:** People don't necessarily know which product gives them the best value. A cheaper package isn't always cheaper per gram, and reviews don't always tell the whole story.



**The product:** A shopping intelligence assistant that compares products, analyses reviews, remembers preferences and learns from receipts.



Possible agents:

- Product Discovery Agent.
- Price and Quantity Comparison Agent.
- Review Intelligence Agent.
- Shopping Advisor.
- Receipt Analysis Agent.
- Spending Analytics Agent.

**Buildathon angle:** Evaluate different models on the same shopping tasks.



For example:

- Can a cheaper model correctly extract product quantities?
- Can it calculate price per 100 g?
- Can it identify misleading comparisons?
- Can it distinguish product variants?
- Can it recommend the right product based on user preferences?

Measure accuracy, task completion, cost and latency.



Can this be the problem statement and the Buildathon event, and how can it align more so that this becomes the best????




Yes, absolutely—**this can be your problem statement**, but with one crucial distinction: 

In this hackathon, **ShopWise is your domain benchmark**, while your actual **hackathon submission must be built on and submitted to the [Nasiko](https://github.com/Nasiko-Labs/nasiko) eval platform**.

If you just build a shopping app, you will miss the judging criteria. But if you frame ShopWise as **"Extending Nasiko with Evals for Deployed Multi-Agent Systems (ShopWise Case Study)"**, you directly target the hardest, highest-impact category in the hackathon (**"Evals for deployed agents"**).

---

### Why this alignment is a potential winner

Look at the hackathon PDF rules and judging criteria:
1. **Core Problem Statement**: *"Is a Cheaper Model Good Enough for Your Work?"*
2. **Current Nasiko Limitation**: It only evaluates single-agent coding tasks (Claude Code on Rust). The PDF explicitly asks:
   > *"Most teams... run agents that aren't coding agents at all. [...] Direction: **Evals for deployed agents** — turn real conversations/tasks into test cases with an expected outcome, replay them against a cheaper model through the router, grade them, and report quality and cost side by side."*
3. **Judging Criteria (70% on impact & data)**: Reach (25%), Trustworthy Results (25%), Real Numbers (20%), Engineering Quality (20%).

By building **Evals for Multi-Agent Shopping Intelligence**, you answer the exact question:
> *"Does our shopping assistant really need Claude 3.5 Sonnet / GPT-4o to calculate unit prices, parse receipt OCR, and compare reviews, or does a model costing 80% less (e.g. Gemini Flash / Llama-3.1-8B) perform with 98% accuracy?"*

---

### How to Structure It to Win

#### 1. The Real-World Test Suite (The "Ground Truth" Dataset)
Build a curated benchmark of **50–100 deterministic shopping tasks** with exact ground truth:
* **Unit Price / Shrinkflation Math**: Real product weights, prices, multi-packs. (Exact numeric match: e.g., "\$4.29 for 14 oz" vs "\$5.99 for 20 oz" $\rightarrow$ unit price per 100g).
* **Receipt Parsing**: Raw OCR receipts where items, quantities, discounts, and tax must be correctly extracted.
* **Review Sentiment / Fluff Detection**: Real reviews with seeded deceptive/sponsored patterns (grading whether the model flags fake/misleading claims).
* **Constraint Recommendation**: User profile constraints (e.g., "gluten-free, under \$15, high protein") $\rightarrow$ rule-based grading of whether the recommended product violated any constraint.

#### 2. The Nasiko Integration (Where you write code)
In Nasiko's repo (`server/src/evals/`, `evals/`, or A2A protocol):
* **Deterministic Grading Engine**: Instead of just Cargo test runs, add structured JSON schema and numeric tolerance checks (e.g., unit price within $\pm 0.01$).
* **Model Replay via Nasiko Router**: Route tasks through `gpt-4o` / `claude-3-5-sonnet` vs `gemini-1.5-flash` / `llama-3.1-8b` / `mistral-small` through Nasiko’s LLM Router to log **exact token costs and latencies**.
* **Failure Cause Categorization**: Group failures (e.g., "hallucinated pack size", "math error", "missed dietary restriction") in Nasiko's report generator.

#### 3. Voice Agent Tie-in (ElevenLabs bonus)
Use the provided ElevenLabs Hacker Guide:
* Create a **voice shopping assistant interface** (ElevenLabs Conversational AI) on top of the tested agent pipeline.
* Eval test case: Voice transcript ambiguity handling (e.g., spoken quantities "two and a half pounds") passed to the models.

---

### The Pitch & Deliverables (Aligned with Hackathon Checklist)

1. **Pull Request / Repo**: Extension to Nasiko supporting structured task evals & deterministic validation.
2. **The Numbers (Report)**: 
   > *"We tested 80 shopping intelligence tasks across 4 models. Result: **Model X (Gemini Flash / Llama-3) achieves 96% of GPT-4o's accuracy at 82% lower cost and 3x lower latency**, making it the optimal choice for production shopping agents."*
3. **Demo Video (3 min)**:
   * **0:00–0:45**: Show the ShopWise agent (or voice interface) failing/succeeding on a complex unit-price comparison.
   * **0:45–2:00**: Run `nasiko eval runs create` benchmarking expensive vs cheap models on the dataset.
   * **2:00–3:00**: Show Nasiko's final comparison report with exact cost, latency, and accuracy trade-offs.

This gives you a consumer-facing product story (ShopWise) wrapped in the technical infrastructure solution the judges are explicitly scoring.