# common/logging.py

import logging
import sys
import uuid
import time
from contextlib import contextmanager

def get_logger(name: str):
    """Create or return a logger with stdout handler and correlation ID support."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] [%(correlation_id)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger

class CorrelationIdFilter(logging.Filter):
    """Attach a short correlation ID to each log record if not already present."""
    def filter(self, record):
        if not hasattr(record, "correlation_id"):
            record.correlation_id = uuid.uuid4().hex[:8]
        return True

# ------------------------
# Perf logging helpers
# ------------------------
_perf_logger = None

def get_perf_logger():
    """Return a singleton perf logger with correlation ID filter attached."""
    global _perf_logger
    if _perf_logger is None:
        _perf_logger = get_logger("perf")
        _perf_logger.addFilter(CorrelationIdFilter())
    return _perf_logger

@contextmanager
def time_block(label: str):
    """Log the elapsed time (ms) for a code block with the given label."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed_ms = (time.perf_counter() - start) * 1000
        get_perf_logger().info(f"{label} took {elapsed_ms:.2f} ms")
