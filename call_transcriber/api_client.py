import requests


class ApiError(Exception):
    """The API call failed. `retryable` says whether trying again could help."""

    def __init__(self, message, retryable):
        super().__init__(message)
        self.retryable = retryable


class ApiClient:
    def __init__(self, url, timeout=10):
        self.url = url
        self.timeout = timeout

    def send(self, payload):
        try:
            response = requests.post(self.url, json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            raise ApiError(f"request failed: {exc}", retryable=True) from exc

        status = response.status_code
        if status >= 500 or status in (408, 429):
            raise ApiError(f"temporary API error: HTTP {status}", retryable=True)
        if status >= 400:
            raise ApiError(f"API rejected the request: HTTP {status}", retryable=False)