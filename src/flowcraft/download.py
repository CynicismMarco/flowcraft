"""Download directory helpers."""

import time
from pathlib import Path

_TEMP_SUFFIXES = (".crdownload", ".part", ".tmp")


def wait_for_download(
    directory: Path,
    timeout: float = 30.0,
    poll_interval: float = 0.5,
    stable_seconds: float = 1.0,
) -> Path:
    """Wait for a new completed file to appear in ``directory``."""
    directory = Path(directory)
    if not directory.is_dir():
        raise FileNotFoundError(str(directory))

    existing = {path.name for path in directory.iterdir()}
    deadline = time.monotonic() + timeout
    last_size: int | None = None
    stable_since: float | None = None

    while time.monotonic() < deadline:
        candidates = [
            path
            for path in directory.iterdir()
            if path.is_file()
            and path.name not in existing
            and not path.name.endswith(_TEMP_SUFFIXES)
        ]
        if candidates:
            newest = max(candidates, key=lambda path: path.stat().st_mtime)
            size = newest.stat().st_size
            if last_size == size:
                if stable_since is None:
                    stable_since = time.monotonic()
                elif time.monotonic() - stable_since >= stable_seconds:
                    return newest
            else:
                last_size = size
                stable_since = None
        time.sleep(poll_interval)

    raise TimeoutError(f"在 {timeout} 秒内没有检测到完成的下载文件: {directory}")
