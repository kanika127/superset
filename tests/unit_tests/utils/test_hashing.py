# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
import math
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from superset.utils.hashing import (
    get_hash_algorithm,
    hash_from_dict,
    hash_from_str,
)

# ---------------------------------------------------------------------------
# get_hash_algorithm
# ---------------------------------------------------------------------------


def test_get_hash_algorithm_returns_config_value():
    """get_hash_algorithm returns the HASH_ALGORITHM value from Flask config."""
    mock_app = MagicMock()
    mock_app.config = {"HASH_ALGORITHM": "sha256"}
    with patch("superset.utils.hashing.current_app", mock_app):
        assert get_hash_algorithm() == "sha256"


def test_get_hash_algorithm_returns_md5():
    """get_hash_algorithm returns md5 when configured."""
    mock_app = MagicMock()
    mock_app.config = {"HASH_ALGORITHM": "md5"}
    with patch("superset.utils.hashing.current_app", mock_app):
        assert get_hash_algorithm() == "md5"


# ---------------------------------------------------------------------------
# hash_from_str
# ---------------------------------------------------------------------------


def test_hash_from_str_sha256():
    """SHA-256 hashing produces the expected digest."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_str("test")
        expected = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
        assert result == expected


def test_hash_from_str_md5():
    """MD5 hashing produces the expected digest."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="md5"):
        result = hash_from_str("test")
        expected = "098f6bcd4621d373cade4e832627b4f6"
        assert result == expected


def test_hash_from_str_explicit_algorithm_overrides_config():
    """Passing algorithm= bypasses the configured default."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_str("test", algorithm="md5")
        assert result == "098f6bcd4621d373cade4e832627b4f6"

    with patch("superset.utils.hashing.get_hash_algorithm", return_value="md5"):
        result = hash_from_str("test", algorithm="sha256")
        assert (
            result == "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
        )


def test_hash_from_str_unsupported_algorithm_raises():
    """Unsupported algorithm raises ValueError."""
    with pytest.raises(ValueError, match="Unsupported hash algorithm"):
        hash_from_str("test", algorithm="sha1")


def test_hash_from_str_empty():
    """Hashing an empty string returns the well-known empty-input digest."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_str("")
        expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assert result == expected


def test_hash_from_str_unicode():
    """Unicode strings are hashed via their UTF-8 encoding."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_str("Hello 世界 🌍")
        assert isinstance(result, str)
        assert len(result) == 64


def test_hash_from_str_consistency():
    """Repeated calls with the same input produce the same output."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        results = {hash_from_str("consistency") for _ in range(10)}
        assert len(results) == 1


def test_hash_from_str_md5_vs_sha256_differ():
    """MD5 and SHA-256 produce different digests for the same input."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="md5"):
        md5_result = hash_from_str("compare")
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        sha256_result = hash_from_str("compare")
    assert md5_result != sha256_result
    assert len(md5_result) == 32
    assert len(sha256_result) == 64


# ---------------------------------------------------------------------------
# hash_from_dict
# ---------------------------------------------------------------------------


def test_hash_from_dict_deterministic():
    """Same dict hashes to the same value."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        obj = {"key": "value", "number": 42}
        assert hash_from_dict(obj) == hash_from_dict(obj)


def test_hash_from_dict_key_order_invariant():
    """Key insertion order does not affect the hash (sort_keys=True)."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        obj1 = {"a": 1, "b": 2, "c": 3}
        obj2 = {"c": 3, "a": 1, "b": 2}
        assert hash_from_dict(obj1) == hash_from_dict(obj2)


def test_hash_from_dict_empty():
    """Empty dict produces a valid hex digest."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        result = hash_from_dict({})
        assert isinstance(result, str)
        assert len(result) == 64


def test_hash_from_dict_nested():
    """Nested dicts and lists are hashed correctly."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        obj = {"outer": {"inner": {"deep": "value"}}, "list": [1, 2, 3]}
        result = hash_from_dict(obj)
        assert isinstance(result, str)
        assert len(result) == 64


def test_hash_from_dict_ignore_nan():
    """ignore_nan=True allows dicts containing NaN values."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        obj = {"value": math.nan, "normal": 42}
        result = hash_from_dict(obj, ignore_nan=True)
        assert isinstance(result, str)
        assert len(result) == 64


def test_hash_from_dict_explicit_algorithm():
    """Explicit algorithm parameter on hash_from_dict overrides config."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        md5_result = hash_from_dict({"x": 1}, algorithm="md5")
        sha256_result = hash_from_dict({"x": 1}, algorithm="sha256")
        assert len(md5_result) == 32
        assert len(sha256_result) == 64
        assert md5_result != sha256_result


def test_hash_from_dict_default_serializer():
    """The default callable is forwarded to json.dumps for non-serializable types."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        dt = datetime(2024, 1, 1)
        result = hash_from_dict(
            {"ts": dt},
            default=str,
        )
        assert isinstance(result, str)
        assert len(result) == 64


def test_hash_from_dict_different_values_differ():
    """Dicts with different values produce different hashes."""
    with patch("superset.utils.hashing.get_hash_algorithm", return_value="sha256"):
        h1 = hash_from_dict({"a": 1})
        h2 = hash_from_dict({"a": 2})
        assert h1 != h2
