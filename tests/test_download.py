import threading
import time

import pytest

from flowcraft.download import wait_for_download


def test_waits_for_new_completed_file(tmp_path):
    def create_file():
        time.sleep(0.2)
        (tmp_path / "report.pdf").write_bytes(b"content")

    thread = threading.Thread(target=create_file)
    thread.start()
    try:
        result = wait_for_download(
            tmp_path,
            timeout=5,
            poll_interval=0.05,
            stable_seconds=0.1,
        )
    finally:
        thread.join()

    assert result.name == "report.pdf"
    assert result.read_bytes() == b"content"


def test_times_out_without_new_file(tmp_path):
    (tmp_path / "existing.pdf").write_bytes(b"old")

    with pytest.raises(TimeoutError):
        wait_for_download(tmp_path, timeout=0.3, poll_interval=0.05, stable_seconds=0.1)


def test_ignores_incomplete_downloads(tmp_path):
    (tmp_path / "partial.crdownload").write_bytes(b"partial")

    with pytest.raises(TimeoutError):
        wait_for_download(tmp_path, timeout=0.3, poll_interval=0.05, stable_seconds=0.1)
