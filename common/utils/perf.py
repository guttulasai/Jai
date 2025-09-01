# modular/common/utils/perf.py

import time
from contextlib import contextmanager
import logging

logger = logging.getLogger("perf")

@contextmanager
def time_block(label: str):
    """
    Context manager to measure elapsed time in milliseconds for a code block.
    Logs the result with the 'perf' logger.
    """
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = (time.perf_counter() - start) * 1000  # ms
        logger.info(f"[PERF] {label}: {elapsed:.2f} ms")
