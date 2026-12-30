import json

import pytest

from fmvcore import memory
from fmvcore.testing import seeded

FAKE = seeded()


@pytest.fixture
def film(tmp_path):
    path = tmp_path / FAKE.file_name(extension="mp4")
    path.write_bytes(FAKE.binary(length=64))
    return path


@pytest.fixture
def kept(tmp_path):
    return memory.Memory(store=tmp_path / "deep" / "store.json", version=3)


class TestTheKey:
    def test_the_same_film_and_settings_share_a_key(self, film, kept, tmp_path):
        # Arrange
        copy = tmp_path / "copy.mp4"
        copy.write_bytes(film.read_bytes())

        # Act
        keys = {kept.key_for(path, {"start": 1.0, "dither": 0.5}) for path in (film, copy)}

        # Assert
        assert len(keys) == 1

    def test_another_setting_or_version_changes_the_key(self, film, kept):
        # Arrange
        later = memory.Memory(store=kept.store, version=4)

        # Act
        keys = {
            kept.key_for(film, {"start": 1.0}),
            kept.key_for(film, {"start": 2.0}),
            later.key_for(film, {"start": 1.0}),
        }

        # Assert
        assert len(keys) == 3

    def test_a_large_film_is_told_apart_by_its_end(self, tmp_path):
        # Arrange
        first, second = tmp_path / "a", tmp_path / "b"
        first.write_bytes(bytes(memory.SAMPLE_BYTES + 10))
        second.write_bytes(bytes(memory.SAMPLE_BYTES + 9) + b"\1")

        # Act
        digests = {memory.content_digest(first), memory.content_digest(second)}

        # Assert
        assert len(digests) == 2


class TestRemembering:
    def test_what_was_remembered_comes_back_merged(self, film, kept):
        # Arrange
        key = kept.key_for(film, {})
        kept.remember(key, {"rate": 12.0})

        # Act
        kept.remember(key, {"denoise": 2.0})

        # Assert
        assert kept.recall(key) == {"rate": 12.0, "denoise": 2.0}

    def test_the_film_is_described_beside_what_was_measured(self, film, kept):
        # Arrange
        key = kept.key_for(film, {"start": 0.0})

        # Act
        kept.describe(key, source=film, params={"start": 0.0})

        # Assert
        assert kept.recall(key) == {
            "file": film.name,
            "digest": memory.content_digest(film),
            "window": {"start": 0.0},
        }

    def test_an_unknown_film_has_nothing(self, kept):
        # Arrange
        key = "unknown"

        # Act
        found = kept.recall(key)

        # Assert
        assert found == {}

    @pytest.mark.parametrize(
        "text",
        [
            "not json",
            "[]",
            json.dumps({"version": 2, "sources": {"key": {"rate": 1}}}),
            json.dumps({"version": 3, "sources": []}),
        ],
    )
    def test_a_store_that_cannot_be_used_is_treated_as_empty(self, kept, text):
        # Arrange
        kept.store.parent.mkdir()
        kept.store.write_text(text)

        # Act
        found = kept.recall("key")

        # Assert
        assert found == {}
