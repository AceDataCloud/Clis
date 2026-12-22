"""HTTP client for AceMusic API."""

from typing import Any

import httpx

from acemusic_cli.core.config import settings
from acemusic_cli.core.exceptions import (
    AceMusicAPIError,
    AceMusicAuthError,
    AceMusicError,
    AceMusicTimeoutError,
)


class AceMusicClient:
    """HTTP client for AceDataCloud AceMusic API."""

    def __init__(self, api_token: str | None = None, base_url: str | None = None):
        self.api_token = api_token if api_token is not None else settings.api_token
        self.base_url = base_url or settings.api_base_url
        self.timeout = settings.request_timeout

    def _get_headers(self) -> dict[str, str]:
        """Get request headers with authentication."""
        if not self.api_token:
            raise AceMusicAuthError("API token not configured")
        return {
            "accept": "application/json",
            "authorization": f"Bearer {self.api_token}",
            "content-type": "application/json",
        }

    def request(
        self,
        endpoint: str,
        payload: dict[str, Any],
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Make a POST request to the AceMusic API.

        Args:
            endpoint: API endpoint path
            payload: Request body as dictionary
            timeout: Optional timeout override

        Returns:
            API response as dictionary
        """
        url = f"{self.base_url}{endpoint}"
        request_timeout = timeout or self.timeout

        # Remove None values from payload
        payload = {k: v for k, v in payload.items() if v is not None}

        headers = self._get_headers()

        with httpx.Client() as http_client:
            try:
                response = http_client.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=request_timeout,
                )

                if response.status_code == 401:
                    raise AceMusicAuthError("Invalid API token")

                response.raise_for_status()
                return response.json()  # type: ignore[no-any-return]

            except httpx.TimeoutException as e:
                raise AceMusicTimeoutError(
                    f"Request to {endpoint} timed out after {request_timeout}s"
                ) from e

            except AceMusicAuthError:
                raise

            except httpx.HTTPStatusError as e:
                raise _response_error(e.response) from e

            except Exception as e:
                if isinstance(e, AceMusicAPIError | AceMusicTimeoutError):
                    raise
                raise AceMusicAPIError(message=str(e)) from e

    # Convenience methods
    def generate_audio(self, **kwargs: Any) -> dict[str, Any]:
        """Generate audio using the audios endpoint."""
        if "idempotency_key" in kwargs:
            raise TypeError("ACE Music no longer accepts idempotency_key.")
        kwargs.setdefault("async", True)
        return self.request("/acemusic/audios", kwargs)

    def generate_lyrics(self, **kwargs: Any) -> dict[str, Any]:
        """Generate lyrics using the lyrics endpoint."""
        return self.request("/acemusic/lyrics", kwargs)

    def query_task(self, **kwargs: Any) -> dict[str, Any]:
        """Query task status using the tasks endpoint."""
        return self.request("/acemusic/tasks", kwargs)


def _response_error(response: httpx.Response) -> AceMusicError:
    try:
        body = response.json()
    except ValueError:
        body = None
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict) and isinstance(error.get("code"), str):
        code = error["code"]
        message = f"{code}: {error['message']}" if error.get("message") else code
        identifiers = [f"{key}={body[key]}" for key in ("task_id", "trace_id") if body.get(key)]
        if identifiers:
            message += f" ({', '.join(identifiers)})"
        return AceMusicAPIError(message, code, response.status_code)
    if response.status_code == 403:
        return AceMusicAuthError("Access denied. Check your API permissions.")
    return AceMusicAPIError(response.text, f"http_{response.status_code}", response.status_code)


def get_client(token: str | None = None) -> AceMusicClient:
    """Get a AceMusicClient instance, optionally overriding the token."""
    if token:
        return AceMusicClient(api_token=token)
    return AceMusicClient()
