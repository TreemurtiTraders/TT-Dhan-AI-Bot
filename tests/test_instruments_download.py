import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from algo.instruments import _download_master


class FakeResponse:
    def __init__(self, chunks):
        self.chunks = chunks

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, chunk_size):
        for chunk in self.chunks:
            if isinstance(chunk, Exception):
                raise chunk
            yield chunk


class DownloadMasterTests(unittest.TestCase):
    def test_retries_interrupted_body_and_replaces_with_complete_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scrip_master.csv"
            interrupted = FakeResponse(
                [b"partial", requests.exceptions.ChunkedEncodingError("connection reset")]
            )
            complete = FakeResponse([b"header\n", b"row\n"])

            with patch("algo.instruments.requests.get", side_effect=[interrupted, complete]) as get, \
                    patch("algo.instruments.time.sleep") as sleep:
                _download_master(path, Mock())

            self.assertEqual(path.read_bytes(), b"header\nrow\n")
            self.assertFalse(path.with_name(path.name + ".part").exists())
            self.assertEqual(get.call_count, 2)
            sleep.assert_called_once_with(1)

    def test_raises_after_retries_without_leaving_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scrip_master.csv"
            error = requests.exceptions.ConnectionError("connection reset")

            with patch("algo.instruments.requests.get", side_effect=error) as get, \
                    patch("algo.instruments.time.sleep") as sleep:
                with self.assertRaises(requests.exceptions.ConnectionError):
                    _download_master(path, Mock())

            self.assertEqual(get.call_count, 3)
            self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])
            self.assertFalse(path.exists())
            self.assertFalse(path.with_name(path.name + ".part").exists())

    def test_does_not_retry_permanent_http_client_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scrip_master.csv"
            response = Mock(status_code=404)
            error = requests.exceptions.HTTPError(response=response)

            with patch("algo.instruments.requests.get", side_effect=error) as get, \
                    patch("algo.instruments.time.sleep") as sleep:
                with self.assertRaises(requests.exceptions.HTTPError):
                    _download_master(path, Mock())

            get.assert_called_once()
            sleep.assert_not_called()
            self.assertFalse(path.exists())
            self.assertFalse(path.with_name(path.name + ".part").exists())


if __name__ == "__main__":
    unittest.main()
