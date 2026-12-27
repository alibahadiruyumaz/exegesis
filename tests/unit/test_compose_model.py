"""compose.yaml downloads the model the adapter loads, into the named volume (ADR-0002).

The file is read as text: PyYAML is only in the ``embedding`` group, which ``make check``
does not install. The download itself is checked by hand.
"""

import re
from pathlib import Path

import pytest

from exegesis.infrastructure.bge_m3 import MODEL_ID, REVISION

COMPOSE = Path(__file__).parents[2] / "compose.yaml"
TARGET = "/models/hub/models--BAAI--bge-m3"

# The table in ADR-0002, "Model dosyaları".
MODEL_FILES = {
    "pytorch_model.bin",
    "tokenizer.json",
    "sentencepiece.bpe.model",
    "config.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "modules.json",
    "sentence_bert_config.json",
    "config_sentence_transformers.json",
    "1_Pooling/config.json",
}


def _service(name: str) -> str:
    """The lines of one service, without comments."""
    text = re.sub(r"^\s*#.*\n", "", COMPOSE.read_text(encoding="utf-8"), flags=re.MULTILINE)
    block = re.search(rf"^  {name}:\n((?:    .*\n|\n)+)", text, flags=re.MULTILINE)
    assert block is not None, f"compose.yaml has no {name} service"
    return block[1]


def _items(service: str, key: str) -> list[str]:
    """The entries of a block list such as ``command:``."""
    block = re.search(rf"^    {key}:\n((?:      - .*\n)+)", service, flags=re.MULTILINE)
    assert block is not None, f"no {key} list"
    return [line.strip().removeprefix("- ") for line in block[1].splitlines()]


def test_model_service_downloads_the_ten_files_of_the_adapters_revision() -> None:
    command = _items(_service("model"), "command")

    assert command[:3] == ["hf", "download", MODEL_ID]
    assert command[-2:] == ["--revision", REVISION]
    files = command[3:-2]
    assert len(files) == 10
    assert set(files) == MODEL_FILES


def test_model_service_writes_only_to_the_named_volume() -> None:
    service = _service("model")

    assert _items(service, "volumes") == [f"model:{TARGET}"]
    assert "EXEGESIS_MODEL_DIR" not in service


def test_model_service_keeps_the_weights_inside_the_volume() -> None:
    # By default hf puts large files in /models/hub/blobs, next to the volume, and leaves only
    # links in it: the weights would be lost with the container.
    assert 'HF_HUB_DISABLE_SHARED_BLOBS: "1"' in _service("model")


def test_model_service_gets_no_api_key_and_no_database() -> None:
    service = _service("model")

    assert "API_KEY" not in service
    assert "*database" not in service
    assert "PASSWORD" not in service


@pytest.mark.parametrize("name", ["api", "ingest"])
def test_model_readers_use_the_host_folder_or_the_volume_read_only(name: str) -> None:
    text = COMPOSE.read_text(encoding="utf-8")

    assert f"x-model: &model ${{EXEGESIS_MODEL_DIR:-model}}:{TARGET}:ro\n" in text
    assert "      - *model\n" in _service(name)
    assert re.search(r"^volumes:\n(?:  .*\n)*  model:\n", text, flags=re.MULTILINE)
