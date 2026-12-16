# Model selection and measurements

Measured on 16 December 2026 using the Groq API and local Docker. The model-list endpoint reported both IDs active. The configured default is **openai/gpt-oss-120b**. The alternative is **openai/gpt-oss-20b**. Both use low reasoning effort, temperature 0 and at most 1,500 completion tokens. The agent performs one analysis call on ordinary turns and at most one retry. Explicit confirmation and clear opt-outs can bypass the model. LangGraph orchestrates decisions. Backend code generates authoritative prices, actions and stock outcomes.

## Same dataset across configurations

Each row covers the same 11 synthetic cases in [cases.json](../backend/evaluation/cases.json). The opt-out case bypasses Groq, so cases and model calls are different units. Pass requires all case checks. Latency covers the graph through reply construction and includes embedding startup, local processing, provider time and retries. It excludes benchmark pacing, browser rendering and final commit. The p95 of 11 samples is the maximum. Costs are uncached estimates in USD. The source JSON files include failure replies and token counts.

| Prompt and model | All checks | Intent | Qualification | Provider or validation failures | p50 / p95 ms | Input / output tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| [1.0 · 120B](../backend/evaluation/results/gpt-oss-120b-v1.0.json) | 8/11 | 10/11 | 11/11 | 0 | 1211 / 5464 | 5662 / 2813 | 0.00386569 |
| [1.0 · 20B](../backend/evaluation/results/gpt-oss-20b-v1.0.json) | 3/11 | 4/11 | 10/11 | 6 | 991 / 2722 | 8473 / 1927 | 0.00213413 |
| [1.1 · 120B](../backend/evaluation/results/gpt-oss-120b-v1.1.json) | 11/11 | 11/11 | 11/11 | 0 | 2702 / 5370 | 15654 / 3915 | 0.00794547 |
| [1.1 · 20B](../backend/evaluation/results/gpt-oss-20b-v1.1.json) | 8/11 | 10/11 | 9/11 | 1 | 2057 / 6030 | 21694 / 3674 | 0.00501062 |
| [1.2 · 120B](../backend/evaluation/results/gpt-oss-120b-v1.2.json) | 11/11 | 11/11 | 11/11 | 0 | 1096 / 5403 | 12982 / 2559 | 0.00610095 |
| [1.2 · 20B](../backend/evaluation/results/gpt-oss-20b-v1.2.json) | 8/11 | 8/11 | 10/11 | 2 | 1186 / 2300 | 10387 / 1523 | 0.00231407 |
| [1.3 · 120B](../backend/evaluation/results/gpt-oss-120b-v1.3.json) | 11/11 | 11/11 | 11/11 | 0 | 1112 / 6062 | 13162 / 2643 | 0.00621999 |

Use v1.2 for the latest paired comparison. The smaller model had lower observed cost and tail latency but failed two requests with HTTP 400 and incorrectly interpreted a free-product demand as an opt-out. Fast errors can make a model appear quicker and cheaper. 120B was more reliable in these runs and aligns with the selected model. The 20B baseline suffered rate limiting. The baseline was unpaced, v1.1 used 10-second gaps, v1.2 and v1.3 used 14 seconds. These runs compare the whole application and lack repeated independent trials. Differences cannot be attributed solely to model size or prompting. The 1.3 rerun only tested the default. Groq exposes these [120B](https://console.groq.com/docs/model/openai/gpt-oss-120b) and [20B](https://console.groq.com/docs/model/openai/gpt-oss-20b) IDs. No more specific immutable provider revision was available in these results.

## Retrieval experiment

Three prompts share the same budget-filtered, in-stock pool in each paired trial. Baseline returns the cheapest eligible item. Hybrid uses [BGE small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) through sentence-transformers and pgvector. The encoder was warmed first. [Raw measurements](../backend/evaluation/results/retrieval.json) include SQL in both timings.

| Intended top result | Price-first | BGE | SQL ms | Hybrid ms |
|---|---|---|---:|---:|
| I5440, compact 14-inch | I3530 | I5440 | 21.65 | 51.30 |
| I3530, FHD 120 Hz | I3530 | I3530 | 0.85 | 29.18 |
| G5530, RTX 4050 | I3530 | G5530 | 1.12 | 28.62 |

BGE ranked the intended SKU first on 3/3 prompts, against 1/3 for price ordering. The sample is tiny and intentionally contains distinguishing terms. The production chat also applies usage and other structured constraints. These times include setup effects and do not measure throughput. The Render profile uses [quantized BGE](https://huggingface.co/Xenova/bge-small-en-v1.5/tree/main/onnx) to fit one small web instance. Its two-card smoke test passed but its ranking quality has not been compared at scale. A larger encoder or hosted embedding service might improve recall at increased memory or cost. A separate intent model and a voice stack would add latency and operational complexity without serving the chosen web channel.

See [evaluation](EVALUATION.md) for case semantics and [unit economics](UNIT_ECONOMICS.md) for the pricing method.
