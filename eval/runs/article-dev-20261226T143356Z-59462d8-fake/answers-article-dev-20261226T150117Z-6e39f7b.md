# Answer eval: article (dev)

- status: eksik
- faithfulness (soru ortalaması): 0.6348
- faithfulness (iddia oranı): 0.6471 (22/34)
- judged_answers: 5
- empty_claim_lists: 0
- unjudged: 0
- correct_refusal_rate: 0.0000 (provider_refusal: 0)
- false_refusal_rate: 0.0000 (provider_refusal: 0)
- citation_accuracy (soru ortalaması): 0.9000
- citation_accuracy (toplam): 0.8571 (6/7)
- asked_twice: 0
- recovered: 0

| outcome | answerable | unanswerable |
| --- | --- | --- |
| answered | 5 | 0 |
| low_retrieval | 0 | 0 |
| no_source | 0 | 0 |
| unverified | 0 | 0 |
| provider_refusal | 0 | 0 |
| error | 0 | 0 |
| not_run | 19 | 6 |

- generation_calls: 5
- generation_tokens: 11017 in, 4497 out
- generation_estimated_cost_usd: 0.003350
- generation_seconds: 65.6
- judge_calls: 5
- judge_tokens: 6275 in, 1296 out
- judge_seconds: 66.8

- llm_model: claude-haiku-5-5
- llm_prompt_sha256: 0c0b8dcb49194121e03c085cb5ed51b9d662e9f9ddafe07b15772d083f176336
- judge_model: gemini-3.5-flash-lite
- judge_prompt_sha256: aaefda62b499a49ecbaef848279a296321bb0ad9093341ed83aa2521f36e63c3
- k: 5
- min_top_score: 0.46
- embedding_model: BAAI/bge-m3
- embedding_revision: 5617a9f61b028005a4858fdac845db406aefb181
- gold_set_sha256: 2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3
- run_commit: 59462d884e390ed3a1a02ffc2307898ba8b32ab2
- commit: 6e39f7b61f3aee74e1c9355c8de37db8e54f6cb6
- created_at: 2026-12-26T15:01:17Z

## Dürüstlük notu

n=30 (cevaplanabilir 24, cevaplanamaz 6) küçük bir örneklemdir. Üretim deterministik değildir ve bu tek koşudur. Faithfulness bir LLM değerlendiricinin kararıdır. Maliyet yalnız bildirilen token sayısından tahmin edilir.
