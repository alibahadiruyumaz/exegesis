"""The API with fake dependencies, for a manual run under a real server.

Not collected by pytest and not part of ``make check``. From the repository root::

    uv run uvicorn smoke_app:app --app-dir tests --host 127.0.0.1 --no-proxy-headers

``--no-proxy-headers`` keeps the server from taking the client address from
``X-Forwarded-For``, which would let a local client get past the rate limit.
The fake model has ``ANSWERS`` replies; the next question gets a 503.
"""

import json

from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk

ANSWERS = 8
_CHUNK = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
_REPLY = json.dumps(
    {"answer": "Cevap.", "citations": [{"kanun_no": 4857, "madde_no": "17"}], "no_source": False}
)

# At import time: uvicorn has configured logging by now, and this replaces it.
configure_logging()

app = create_app(
    AnswerService(
        retriever=FakeRetriever([_CHUNK]),
        passages=FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=FakeLLMProvider([_REPLY] * ANSWERS),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
)
