import time
import threading
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Shared session with retry/backoff
_session = requests.Session()
_retry = Retry(
    total=3,
    backoff_factor=0.5,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET", "POST"]
)
_adapter = HTTPAdapter(max_retries=_retry)
_session.mount('https://', _adapter)
_session.mount('http://', _adapter)

# Simple rate limiter (enforces minimum interval between requests)
_lock = threading.Lock()
_last_request = 0.0
_min_interval = 0.5  # seconds between requests by default


def set_min_interval(seconds: float):
    global _min_interval
    _min_interval = float(seconds)


def get(url, **kwargs):
    """Perform a GET using the shared session with basic rate-limiting.

    kwargs: passed to requests.Session.get (timeout, headers, params, etc.)
    """
    global _last_request
    with _lock:
        now = time.time()
        elapsed = now - _last_request
        if elapsed < _min_interval:
            time.sleep(_min_interval - elapsed)
        _last_request = time.time()
    return _session.get(url, **kwargs)
