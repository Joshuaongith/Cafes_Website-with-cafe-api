"""
HTTP client and in-memory cache for communicating with the Cafe REST API.
"""

import time
import uuid

import requests


class CafeAPIError(Exception):
    """Raised when the Cafe API returns an error response."""


class CafeAPIUnavailableError(CafeAPIError):
    """Raised when the Cafe API cannot be reached or times out."""


class CafeAPIClient:
    """Handles HTTP communication and UUID-indexed caching for the Cafe API."""

    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        cache_ttl: int = 60,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self.max_retries = max(1, max_retries)
        self._cache_by_id: dict[str, dict] | None = None
        self._cache_timestamp: float = 0.0

    def _is_cache_valid(self) -> bool:
        """Checks whether the cached cafe dictionary exists and is still fresh."""
        if self._cache_by_id is None:
            return False
        return (time.monotonic() - self._cache_timestamp) < self.cache_ttl

    def invalidate_cache(self) -> None:
        """Clears the cached cafe dictionary after a write operation."""
        self._cache_by_id = None
        self._cache_timestamp = 0.0

    @staticmethod
    def _extract_error_message(response: requests.Response) -> str:
        """Unpacks a readable error string from the API's JSON error payload."""
        try:
            payload = response.json()
        except ValueError:
            return f"API request failed with status {response.status_code}."

        error_data = payload.get("error")
        if isinstance(error_data, dict):
            return " ".join(str(value) for value in error_data.values())
        if error_data:
            return str(error_data)
        return f"API request failed with status {response.status_code}."

    def _request(
        self,
        method: str,
        endpoint: str,
        retry: bool = False,
        **kwargs,
    ) -> requests.Response:
        """
        Executes an HTTP request and translates network errors.
        Retries transient failures up to max_retries times when retry=True.
        """
        url = f"{self.base_url}{endpoint}"
        attempts = self.max_retries if retry else 1
        last_exc: requests.RequestException | None = None

        for attempt in range(attempts):
            try:
                response = requests.request(
                    method, url, timeout=self.timeout, **kwargs
                )
                if (
                    response.status_code in (502, 503, 504)
                    and attempt < attempts - 1
                ):
                    time.sleep(0.5 * (2 ** attempt))
                    continue
                return response
            except requests.RequestException as exc:
                last_exc = exc
                if attempt < attempts - 1:
                    time.sleep(0.5 * (2 ** attempt))

        raise CafeAPIUnavailableError(
            "Unable to reach the Cafe API server. Please confirm it is running."
        ) from last_exc

    def get_all_cafes(self, force_refresh: bool = False) -> list[dict]:
        """Returns all cafes from GET /cafes, serving from cache when fresh."""
        if not force_refresh and self._is_cache_valid():
            return list(self._cache_by_id.values())

        response = self._request("GET", "/cafes", retry=True)
        if response.status_code != 200:
            raise CafeAPIError(self._extract_error_message(response))

        cafes = response.json().get("cafes", [])
        self._cache_by_id = {cafe["id"]: cafe for cafe in cafes}
        self._cache_timestamp = time.monotonic()
        return cafes

    def get_cafe_by_id(self, cafe_id: str) -> dict | None:
        """
        Looks up a single cafe by UUID.
        Uses the warm cache if present; otherwise queries GET /cafes/<uuid>
        directly without overwriting the full-collection cache.
        """
        if self._is_cache_valid() and cafe_id in self._cache_by_id:
            return self._cache_by_id[cafe_id]

        response = self._request("GET", f"/cafes/{cafe_id}", retry=True)
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise CafeAPIError(self._extract_error_message(response))

        return response.json().get("cafe")

    def search_by_location(self, location: str) -> tuple[list[dict], str | None]:
        """
        Queries GET /cafes?location=<location>.
        Returns (cafes, corrected_location), where corrected_location is set only
        when the API fell back to a typo-corrected match.
        """
        response = self._request(
            "GET",
            "/cafes",
            params={"location": location.strip()},
            retry=True,
        )

        if response.status_code == 404:
            return [], None
        if response.status_code != 200:
            raise CafeAPIError(self._extract_error_message(response))

        payload = response.json()
        matched = payload.get("matched_locations", [])
        corrected = (
            None
            if payload.get("exact_match", True)
            else (", ".join(matched) or None)
        )
        return payload.get("cafes", []), corrected

    def add_cafe(
        self,
        payload: dict,
        idempotency_key: str | None = None,
    ) -> tuple[dict, bool]:
        """
        Sends POST /cafes with an Idempotency-Key UUID header and retries safely.
        Returns (cafe_dict, already_exists).
        """
        key = (idempotency_key or str(uuid.uuid4())).strip()
        response = self._request(
            "POST",
            "/cafes",
            json=payload,
            headers={"Idempotency-Key": key},
            retry=True,
        )

        if response.status_code not in (200, 201):
            raise CafeAPIError(self._extract_error_message(response))

        self.invalidate_cache()
        body = response.json()
        return body.get("cafe", {}), bool(body.get("already_exists", False))

    def delete_cafe(self, cafe_id: str, api_key: str) -> str:
        """Sends a single DELETE /cafes/<uuid> request with X-API-Key and clears cache."""
        response = self._request(
            "DELETE",
            f"/cafes/{cafe_id}",
            headers={"X-API-Key": api_key},
            retry=False,
        )

        if response.status_code != 200:
            raise CafeAPIError(self._extract_error_message(response))

        self.invalidate_cache()
        return response.json().get("success", "Successfully deleted the cafe.")