# Retrieval eval: hybrid (dev)

- config: hybrid
- split: dev
- k: 5
- Recall@5: 0.6458
- MRR@5: 0.4646
- measured_count: 24
- unanswerable_count: 6
- draft_count: 0
- retriever: hybrid/chunks(rrf_k=60,depth=20)
- embedding_model: BAAI/bge-m3
- embedding_revision: 5617a9f61b028005a4858fdac845db406aefb181
- created_at: 2026-12-15T08:32:11Z
- commit: efdff2f9597e18fc2d6176d624d840219ed9a4ab
- dirty: false
- gold_set_sha256: 2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3

## Dürüstlük notu

`k` parça sayısıdır. C, B ile aynı madde bazlı parçaları arar; madde bazlı bir parça tek maddeye değdiği için C, Recall'da A'ya göre dezavantajlı görünebilir. Aynı maddenin birden çok parçası ilk k'da birden çok yer tutabilir. n=24 küçük bir örneklemdir; küçük farklar anlamlı olmayabilir.

`gold_set_sha256` dosyanın ham baytlarındandır; git `core.autocrlf` satır sonlarını değiştirdiğinde aynı içerik başka bir makinede farklı özet verebilir.
