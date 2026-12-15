
from app.services.knowledge import (
    split_into_chunks,
    extract_text
)


def test_chunking_returns_chunks():

    text = "A" * 1600

    chunks = split_into_chunks(
        text,
        chunk_size=700,
        overlap=100
    )

    assert len(chunks) == 3


def test_chunk_overlap():

    text = "abcdefghijklmnopqrstuvwxyz"

    chunks = split_into_chunks(
        text,
        chunk_size=12,
        overlap=3
    )

    assert chunks[0][-3:] == chunks[1][:3]


def test_unsupported_file():

    try:
        extract_text("sample.xlsx")
        assert False

    except ValueError:
        assert True
