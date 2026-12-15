# Retrieval eval: article (dev)

- config: article
- split: dev
- k: 5
- Recall@5: 0.8125
- MRR@5: 0.6333
- measured_count: 24
- unanswerable_count: 6
- draft_count: 0
- retriever: vector/chunks
- embedding_model: BAAI/bge-m3
- embedding_revision: 5617a9f61b028005a4858fdac845db406aefb181
- created_at: 2026-12-15T08:31:20Z
- commit: efdff2f9597e18fc2d6176d624d840219ed9a4ab
- dirty: false
- gold_set_sha256: 2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3

## Dürüstlük notu

`k` parça sayısıdır. Sabit boy bir parça birden çok maddeye değebilirken madde bazlı bir parça tek maddeye değer; bu yüzden B, Recall'da A'ya göre dezavantajlı görünebilir. Uzun bir madde her iki yapılandırmada da ilk k'da birden çok yer tutabilir. n=24 küçük bir örneklemdir; küçük farklar anlamlı olmayabilir.

`gold_set_sha256` dosyanın ham baytlarındandır; git `core.autocrlf` satır sonlarını değiştirdiğinde aynı içerik başka bir makinede farklı özet verebilir.
