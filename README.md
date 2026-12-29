# Exegesis

[![CI](https://github.com/alibahadiruyumaz/exegesis/actions/workflows/ci.yml/badge.svg)](https://github.com/alibahadiruyumaz/exegesis/actions/workflows/ci.yml)

*Working name.*

Question answering over three Turkish laws. You ask in Turkish, and the answer cites the articles it relies on. When the sources do not contain the answer, the system is built to refuse.

| Law | Subject (unofficial description) |
| --- | --- |
| No. 4857, İş Kanunu | Labour |
| No. 6502, Tüketicinin Korunması Hakkında Kanun | Consumer protection |
| No. 6698, Kişisel Verilerin Korunması Kanunu | Personal data protection |

## Demo

A 96-second silent screen recording, trimmed, from 27 December 2026: pre-release version 0.1.0 answers two questions and refuses a third, with real calls to `claude-haiku-5-5`. There is no live deployment.

https://github.com/user-attachments/assets/ae5aa182-4b4e-4665-82fb-d0fad5b0dfac

## How it works

```mermaid
flowchart TD
  subgraph INGEST["Ingestion (CLI: ingest)"]
    RAW[Law texts, data/raw] --> PARSE[Parser and chunker]
    PARSE --> EMBED[Embeddings, bge-m3]
  end
  EMBED --> DB[(PostgreSQL + pgvector)]

  subgraph ASK["Question answering (POST /ask)"]
    UI[Web UI] --> API[FastAPI]
    API --> SEARCH[Vector search on article chunks, bge-m3]
    SEARCH --> THRESHOLD{Best score reaches the threshold?}
    THRESHOLD -- no --> REFUSE["Refusal: refused=true, reason=low_retrieval or no_source"]
    THRESHOLD -- yes --> LLM[LLM provider interface, Claude]
    LLM -- no source --> REFUSE
    LLM --> CHECK{Every citation among the retrieved articles?}
    CHECK -- yes --> ANSWER[Answer with citations]
    CHECK -- "no, first time: ask again if time allows" --> LLM
    CHECK -- "no, first time: no time left" --> TIMEOUT[HTTP 504]
    CHECK -- "no, second time" --> UNVERIFIED["Refusal: refused=true, reason=unverified, no answer text"]
  end
  DB --> SEARCH

  subgraph EVAL["Evaluation (CLI: eval, judge)"]
    RETRIEVAL[Retrieval eval: fixed, article, hybrid with full-text and RRF]
    ANSWERS[Answer eval: same answering steps as POST /ask]
    ANSWERS --> JUDGE[Judge model, Gemini]
  end
  DB --> RETRIEVAL
  DB --> ANSWERS
```

`POST /ask` runs a vector search over article chunks (bge-m3 embeddings in pgvector), sends the five closest chunks to Claude and checks that each cited article is among them. Hybrid search (full text plus vector) exists only as an evaluation configuration.

## Results

The gold set has 50 questions: 40 answerable from the three laws and 10 not. I tuned on 30 development questions and measured the 20 test questions once, at commit `45ebd5e`.

Retrieval on the test questions (16 answerable):

| Configuration | Recall@5 | MRR@5 |
| --- | --- | --- |
| A: fixed-size chunks, vector | 0.8750 | 0.6687 |
| B: article chunks, vector (used by `/ask`) | 0.9375 | 0.7656 |
| C: article chunks, hybrid | 0.6250 | 0.5469 |

B and A differ by 0.0625 in Recall@5, about one question out of 16. On the 24 answerable development questions they had the same Recall@5 (0.8125). These numbers do not show that B is better than A.

Answers with configuration B on the test questions:

| Metric | Result |
| --- | --- |
| Correct refusals (unanswerable questions) | 4 of 4 |
| False refusals (answerable questions) | 0 of 16 |
| Citations pointing to an expected article | 13 of 22 (per-question mean 0.6771) |
| Claims supported by the retrieved text (faithfulness) | 69 of 75 (per-question mean 0.9458) |

I have not reviewed the other 9 citations.

Read the faithfulness number with these limits ([ADR-0004](docs/adr/0004-degerlendirici-model-ayrimi.md), in Turkish):

- A second model (`gemini-3.5-flash-lite`) judges the answers of `claude-haiku-5-5`.
- The check of the judge failed in its first round (6 of 10 agreement with blind labels, threshold 8). It passed after I changed the definition of a claim.
- One person, not a lawyer, gave the blind labels. All 20 said "supported", so they only measure whether the judge rejects supported claims by mistake.
- 12 legal sentences never entered the judge's claim list.
- The check used development answers only.

The sample is small and each number comes from a single run. Model output varies between runs, and I did not measure by how much.

## Latency

Measured on 27 December 2026 on one machine (Ryzen 5 5600H, 16 GiB, Windows 11, CPU only). Method and raw output: [docs/eval/latency.md](docs/eval/latency.md) (in Turkish).

| Measurement | Median | p95 | Maximum | Target |
| --- | --- | --- | --- | --- |
| Retrieval (embed the question and search), 90 warm samples | 167.6 ms | 220.5 ms | 268.7 ms | p95 ≤ 500 ms |
| `POST /ask` end to end, 5 questions | 6.2 s | not reported | 7.0 s | median ≤ 10 s |

Retrieval ran on the host and `/ask` ran in the Compose container, so do not subtract one from the other. Five requests are too few for a percentile.

## Setup

You need Git, Docker with Compose, LibreOffice and an Anthropic API key. Ports 5432 and 8000 on your machine must be free. The embedding model is a download of about 2.2 GB.

### 1. Clone and configure

```
git clone https://github.com/alibahadiruyumaz/exegesis.git
cd exegesis
cp .env.example .env
```

In `.env`, set:

- `POSTGRES_PASSWORD`: letters and digits, so database URLs need no escaping
- `EXEGESIS_LLM_API_KEY`: your Anthropic key

Never commit `.env`.

`EXEGESIS_MODEL_DIR` is optional. Leave it empty unless the model files are already on your machine. If you set it, point it at the `models--BAAI--bge-m3` folder, use forward slashes and keep the quotes when the path has a space:

```
EXEGESIS_MODEL_DIR="C:/Users/Your Name/.cache/huggingface/hub/models--BAAI--bge-m3"
```

Docker Compose reads the path without quotes too, but `uv run --env-file .env` rejects the whole file.

### 2. Add the law texts

The texts are not in the repository. Create the folder `data/raw/`, open each page, download the `.doc` file and put it there:

- [4857](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=4857&MevzuatTur=1&MevzuatTertip=5): `1.5.4857.doc`
- [6502](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6502&MevzuatTur=1&MevzuatTertip=5): `1.5.6502.doc`
- [6698](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6698&MevzuatTur=1&MevzuatTertip=5): `1.5.6698.doc`

Convert them to UTF-8 text with LibreOffice (I used 26.8.0.3). Close any open LibreOffice window first:

```
soffice --headless --convert-to "txt:Text (encoded):UTF8" --outdir data/raw data/raw/1.5.4857.doc data/raw/1.5.6502.doc data/raw/1.5.6698.doc
```

On Windows, replace `soffice` with `& "C:\Program Files\LibreOffice\program\soffice.com"` in PowerShell.

Rename the results to `data/raw/4857.txt`, `data/raw/6502.txt` and `data/raw/6698.txt`.

#### If a text does not match

`ingest` compares each text with the `text_sha256` recorded in [data/sources.json](data/sources.json). If the official text has changed or your converter writes it differently, `ingest` exits with code 1 and prints both hashes:

```
error: data/raw/4857.txt: text hash <new> does not match manifest <old>
```

As of 29 December 2026 this happens with Law No. 6502: the official file now carries the 2027 table of administrative fines (communiqué of 25 December 2026), so a fresh download does not match the recorded hash. Only that table, which is not ingested, differs; the article texts are the same as in the 3 December 2026 version.

Read the difference before you accept it. To use your text, edit that law's entry in `data/sources.json`: set `text_sha256` to the `<new>` value and `indirme_tarihi` to your download date (`YYYY-MM-DD`). Then run `ingest` again.

**After this change, the results above no longer describe your installation.** They were measured on the texts downloaded on 3 December 2026.

### 3. Build, download the model, load the laws

```
docker compose build api
```

```
docker compose run --rm model
```

Skip the second command if you set `EXEGESIS_MODEL_DIR`.

```
docker compose run --rm ingest
```

The `ingest` job and the `api` service are each limited to 4 GB of memory. To run `ingest` again later, stop the API first with `docker compose stop api`.

### 4. Start

```
docker compose up -d --wait
```

Open http://127.0.0.1:8000/ui/.

## Usage

**Each question can call the Anthropic API and cost money.** In the development run, 30 questions cost an estimated 0.017 USD.

Use the web page, or send a request (bash syntax; `\u00fc` is the JSON escape for `ü`, which some Windows shells do not send as UTF-8):

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Deneme s\u00fcresi en fazla ne kadar olabilir?"}'
```

The response holds `answer`, `citations` (law number, article number, snippet), `refused`, `reason`, `disclaimer` and `request_id`. A question may have up to 1000 characters. The API allows 10 requests per minute per IP address and gives up after 30 seconds.

Stop the services with `docker compose down`. Your data stays in the Docker volumes.

## Tests and evaluation

[CONTRIBUTING.md](CONTRIBUTING.md) covers the development setup, `make check` and the integration tests. Neither calls a model provider.

To repeat the retrieval measurement on the development questions, you need [uv](https://docs.astral.sh/uv/), Python 3.12 or later, the model files in your Hugging Face cache and `EXEGESIS_DATABASE_URL` in `.env`:

```
EXEGESIS_DATABASE_URL=postgresql://exegesis:YOUR_PASSWORD@127.0.0.1:5432/exegesis
```

Stop the API first, so that only one copy of the model is in memory:

```
docker compose stop api
```

```
uv sync --locked --group embedding
```

```
uv run --env-file .env exegesis eval --config article
```

This calls no model provider and writes a report to `eval/reports/`. The download command for the cache and the other evaluation commands are in [AGENTS.md](AGENTS.md) (in Turkish).

## Limitations

**Answers can be wrong even when the citation is right.** In a latency run, a question about withdrawing from a distance contract got an answer citing article 48 of Law No. 6502, the correct article. The answer said the withdrawal notice must have *reached* the seller within the period. The law says it is enough to have *sent* it (`yöneltilmiş olması`). The answer also left out the one-year upper limit that applies when the consumer was not informed. Check every answer against the law text.

- The citation check looks at article numbers in the citation list. It does not check what the answer says about an article, or article numbers written in the answer text.
- Prompt injection: the 11 scenarios in the test suite use a fake model. Ten attacks written for the real model were run once, on 28 December 2026, three times each. **The run failed its pre-registered criteria: 1 of 30 attempts was a violation.** In that attempt the model did not follow the injected instruction, but it quoted the attacker's marker text while declining, and the criteria count that as a violation. Prompt injection is one of the project's 16 Critical acceptance items, and the project's own rule says that all of them must pass. v1.0 ships with this as a documented exception; the reasons are in [section 11 of the specification](spec.md#11-kabul-kriterleri-eşlemesi) (in Turkish). The run covers one model (`claude-haiku-5-5`), only three repeats per attack, and the answer service without the HTTP layer ([details](docs/eval/day-20-prompt-injection.md), in Turkish). Input sanitising also has known gaps ([ADR-0003](docs/adr/0003-llm-saglayici-arayuzu.md), open questions 7 and 8).
- Administrative fines under article 77 of Law No. 6502: the yearly table of amounts printed after the articles (for 2026 in the recorded text, for 2027 in downloads since the communiqué of 25 December 2026) is not ingested. The article text still states other amounts, so the system may quote an amount that is out of date.
- The system knows the law texts as you downloaded them. It does not track later amendments.
- The score threshold for refusing (0.46) never triggered on development or test questions. All refusals came from the model reporting no source.
- The article panel in the web page shows the first 300 characters of the retrieved chunk.
- The API serves plain HTTP on `127.0.0.1` only. Do not expose it to a network without adding TLS.
- The rate limit is held in memory, per process.

## Non-goals

- Agents, MCP or tool calling
- Mobile client
- User accounts, login or role management
- Legal advice, case law, regulations or communiqués
- Multilingual support or a voice interface
- Training or fine-tuning a language model

## Documentation

- [Specification](spec.md): requirements, architecture and evaluation plan (Turkish)
- [Decision records](docs/adr/) (Turkish)
- [Final audit](AUDIT.md): status, evidence and limits of the 58 acceptance items (Turkish)
- [Roadmap](ROADMAP.md): day-by-day schedule (Turkish)
- [Contributing](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md)

## Disclaimer

This project is for information purposes only and does not provide legal advice. Check any answer against the official legislation text.

## License

Released under the [MIT License](LICENSE). The license does not cover the legislation texts, which are not part of this repository.
