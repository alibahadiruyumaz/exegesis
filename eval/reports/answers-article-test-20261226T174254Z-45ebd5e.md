# Answer eval: article (test)

- status: tam
- faithfulness (soru ortalaması): 0.9458
- faithfulness (iddia oranı): 0.9200 (69/75)
- judged_answers: 16
- empty_claim_lists: 0
- unjudged: 0
- correct_refusal_rate: 1.0000 (provider_refusal: 0)
- false_refusal_rate: 0.0000 (provider_refusal: 0)
- citation_accuracy (soru ortalaması): 0.6771
- citation_accuracy (toplam): 0.5909 (13/22)
- asked_twice: 0
- recovered: 0

| outcome | answerable | unanswerable |
| --- | --- | --- |
| answered | 16 | 0 |
| low_retrieval | 0 | 0 |
| no_source | 0 | 4 |
| unverified | 0 | 0 |
| provider_refusal | 0 | 0 |
| error | 0 | 0 |
| not_run | 0 | 0 |

- generation_calls: 20
- generation_tokens: 49560 in, 15985 out
- generation_estimated_cost_usd: 0.012948
- generation_seconds: 96.8
- judge_calls: 16
- judge_tokens: 22752 in, 2849 out
- judge_seconds: 111.4

- llm_model: claude-haiku-5-5
- llm_prompt_sha256: 0c0b8dcb49194121e03c085cb5ed51b9d662e9f9ddafe07b15772d083f176336
- judge_model: gemini-3.5-flash-lite
- judge_prompt_sha256: 036e689404767d668719365a30d478c91b17bb552637b2e1950c4bfeda115e38
- k: 5
- min_top_score: 0.46
- embedding_model: BAAI/bge-m3
- embedding_revision: 5617a9f61b028005a4858fdac845db406aefb181
- gold_set_sha256: 2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3
- run_commit: 45ebd5ee42d84fbcf0a8052d3d77fc80c1492e80
- commit: 45ebd5ee42d84fbcf0a8052d3d77fc80c1492e80
- created_at: 2026-12-26T17:42:54Z

## Dürüstlük notu

n=20 (cevaplanabilir 16, cevaplanamaz 4) küçük bir örneklemdir. Üretim deterministik değildir ve bu tek koşudur. Faithfulness bir LLM değerlendiricinin kararıdır. Maliyet yalnız bildirilen token sayısından tahmin edilir.
