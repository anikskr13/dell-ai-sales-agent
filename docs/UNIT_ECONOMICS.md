# Unit economics

All examples are synthetic. Currency is USD for inference. INR laptop prices are illustrative and no commercial revenue is measured. Spending authorization is ₹0. No service was purchased.

## Rates checked 16 December 2026

[Groq GPT-OSS 120B](https://console.groq.com/docs/model/openai/gpt-oss-120b) lists $0.33 per million input and $0.71 per million output tokens. [Groq GPT-OSS 20B](https://console.groq.com/docs/model/openai/gpt-oss-20b) lists $0.17 and $0.36. We apply the uncached input price to all reported input tokens. The provider may apply cache discounts or free quotas. Missing provider usage cannot be costed. These are estimates, not invoices.

## Measured synthetic cohort

The [16 December management snapshot](SAMPLE_REPORT.txt) covers **40 chat attempts, 17 leads, 3 simulated orders and 2 consultations**. It includes partial smoke runs, deliberate failures and deterministic actions with zero model tokens.

| Component | Calculation | Estimate |
|---|---|---|
| Chat | (35,776 × 0.33 + 8,040 × 0.71) / 1,000,000 | $0.01751448 |
| One management insight | (593 × 0.33 + 146 × 0.71) / 1,000,000 | $0.00029935 |
| Together | Sum | $0.01781383 |
| Chat per attempt | 0.01751448 / 40 | $0.00043786 |
| Chat per conversion | 0.01751448 / 5 | $0.00350290 |
| Including insight per attempt | 0.01781383 / 40 | $0.00044535 |
| Including insight per conversion | 0.01781383 / 5 | $0.00356277 |

A retry is another logged attempt, whereas a replay of a successful request is served from history without another log. The dashboard shows chat-only estimates. The report call is stored separately. Evaluation traffic is experimental and excluded. Zero denominators produce N/A.

## Planning assumptions

Let F be monthly fixed hosting, database, Redis, disk and embedding-compute cost. Let M be the monthly message count and E the cost per email. For N chat attempts and 30 reports estimate a monthly total of **F + M × E + N × 0.000437862 + 30 × 0.00029935**. Divide the same total by N or by the number of converted leads for the two unit costs. Include taxes, staff time, monitoring, network charges and support separately for a business case.

BGE runs on the same CPU with no external embedding fee. Local Docker, PostgreSQL, Redis and Mailpit use existing equipment. Electricity and hardware depreciation are unmeasured. The illustrative table assumes no incremental hosting bill, no message fee within a sandbox allowance, the same traffic mix and one conversion per 20 attempts. That ratio is an assumption, not the measured conversion rate. Rows are mathematical projections, not free-tier capacity claims.

| Attempts/month | Assumed conversions | Estimated inference incl. reports | Per conversion |
|---:|---:|---:|---:|
| 1,000 | 50 | $0.44684 | $0.00894 |
| 10,000 | 500 | $4.38760 | $0.00878 |
| 100,000 | 5,000 | $43.79518 | $0.00876 |

The [Render free tier](https://render.com/docs/free) can sleep and its free database expires. Continuous production service requires an independently priced infrastructure plan. The projections authorize no expenditure.
