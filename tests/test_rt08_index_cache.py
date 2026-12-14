"""Exercise the isolated vector cache without loading any weights."""

from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/phase6"))
from rt08_index_cache import bind_profile, insert_embeddings, key


def test_completed_batches_resume_after_failure():
    inputs = {key(text): text for text in ("longest text", "second", "third")}
    vector = [1.0] + [0.0] * 1023
    calls = []

    def first(texts):
        if calls:
            raise RuntimeError("interrupted")
        calls.extend(texts)
        return [vector]

    with sqlite3.connect(":memory:") as db:
        with pytest.raises(RuntimeError, match="interrupted"):
            insert_embeddings(db, inputs, first, maximum=1)
        assert db.execute("SELECT COUNT(*) FROM vectors").fetchone()[0] == 1
        resumed = []

        def encode_more(texts):
            resumed.extend(texts)
            return [vector] * len(texts)

        insert_embeddings(db, inputs, encode_more, maximum=2)
        assert not set(calls).intersection(resumed)
        assert set(calls + resumed) == set(inputs.values())


def test_cache_rejects_profile_change_and_tampered_blob():
    with sqlite3.connect(":memory:") as db:
        bind_profile(db, {"device": "cuda", "precision": "float32"})
        with pytest.raises(ValueError, match="profile changed"):
            bind_profile(db, {"device": "cpu", "precision": "float32"})
        inputs = {key("text"): "text"}
        insert_embeddings(db, inputs, lambda _: [[1.0] + [0.0] * 1023])
        db.execute("UPDATE vectors SET vector = ?", (b"foreign",))
        with pytest.raises(ValueError, match="checksum mismatch"):
            insert_embeddings(db, inputs, lambda _: [])


def test_invalid_vectors_do_not_partially_commit_a_batch():
    inputs = {key(text): text for text in ("good", "bad")}
    with sqlite3.connect(":memory:") as db:
        with pytest.raises(Exception, match="CONSISTENCY_FAILED"):
            insert_embeddings(db, inputs, lambda _: [[1.0] + [0.0] * 1023, [0.0] * 1024])
        assert db.execute("SELECT COUNT(*) FROM vectors").fetchone()[0] == 0
