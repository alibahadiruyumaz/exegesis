# Exegesis

[![CI](https://github.com/alibahadiruyumaz/exegesis/actions/workflows/ci.yml/badge.svg)](https://github.com/alibahadiruyumaz/exegesis/actions/workflows/ci.yml)

*Working name.*

Question answering over Turkish legislation. Every answer cites the article it relies on, and the system refuses to answer when the sources do not contain the answer.

## Status

Early development. There is no runnable code yet. The sections below describe what is planned.

## Planned scope

- Three laws: Labour Law (No. 4857), Consumer Protection Law (No. 6502), Personal Data Protection Law (No. 6698)
- Questions and answers in Turkish
- REST API, single-page web interface and a command-line tool (`ingest`, `eval`)
- PostgreSQL with pgvector and full-text search, run with Docker Compose
- Quality measured on a 50-question gold set (30 development, 20 test) across three retrieval configurations
- Live demo

## Non-goals

- Agents, MCP or tool calling
- Mobile client
- User accounts, login or role management
- Legal advice, case law, regulations or communiqués
- Multilingual support or a voice interface
- Training or fine-tuning a language model

## Documentation

Both documents are in Turkish.

- [Specification](spec.md): requirements, architecture and evaluation plan
- [Roadmap](ROADMAP.md): day-by-day schedule

## Getting started

Not runnable yet. Setup instructions will be added together with the toolchain.

## Disclaimer

This project is for information purposes only and does not provide legal advice. Check any answer against the official legislation text.

## License

Released under the [MIT License](LICENSE). The license does not cover the legislation texts, which are not part of this repository.
