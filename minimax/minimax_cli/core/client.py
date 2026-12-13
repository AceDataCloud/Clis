"""HTTP client for MiniMax API."""

from collections.abc import Iterator
from typing import Any

import httpx

from minimax_cli.core.config import settings
from minimax_cli.core.exceptions import (
    MiniMaxAPIError,
    MiniMaxAuthError,
    MiniMaxTimeoutError,
)


class MiniMaxClient:
    """HTTP client for AceDataCloud MiniMax API."""

    def __init__(self, api_token: str | None = None, base_url: str | None = None):
        self.api_token = api_token if api_token is not None else settings.api_token
        self.base_url = base_url or settings.api_base_url
        self.timeout = settings.request_timeout

    def _get_headers(self) -> dict[str, str]:
        """Get request headers with authentication."""
        if not self.api_token:
            raise MiniMaxAuthError("API token not configured")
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
        """Make a POST request to the MiniMax API.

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

        with httpx.Client() as http_client:
            try:
                response = http_client.post(
                    url,
                    json=payload,
                    headers=self._get_headers(),
                    timeout=request_timeout,
                )

                if response.status_code == 401:
                    raise MiniMaxAuthError("Invalid API token")

                if response.status_code == 403:
                    raise MiniMaxAuthError("Access denied. Check your API permissions.")

                response.raise_for_status()
                return response.json()  # type: ignore[no-any-return]

            except httpx.TimeoutException as e:
                raise MiniMaxTimeoutError(
                    f"Request to {endpoint} timed out after {request_timeout}s"
                ) from e

            except MiniMaxAuthError:
                raise

            except httpx.HTTPStatusError as e:
                raise MiniMaxAPIError(
                    message=e.response.text,
                    code=f"http_{e.response.status_code}",
                    status_code=e.response.status_code,
                ) from e

            except Exception as e:
                if isinstance(e, MiniMaxAPIError | MiniMaxTimeoutError):
                    raise
                raise MiniMaxAPIError(message=str(e)) from e

    def chat_completions(self, **kwargs: Any) -> dict[str, Any]:
        return self.request("/minimax/chat/completions", kwargs)

    def stream_chat_completions(self, **kwargs: Any) -> Iterator[str]:
        endpoint = "/minimax/chat/completions"
        payload = {key: value for key, value in kwargs.items() if value is not None}
        payload["stream"] = True
        headers = self._get_headers()
        headers["accept"] = "text/event-stream"
        try:
            with (
                httpx.Client() as http_client,
                http_client.stream(
                    "POST",
                    f"{self.base_url}{endpoint}",
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                ) as response,
            ):
                if response.status_code == 401:
                    raise MiniMaxAuthError("Invalid API token")
                if response.status_code == 403:
                    raise MiniMaxAuthError("Access denied. Check your API permissions.")
                if not response.is_success:
                    response.read()
                response.raise_for_status()
                yield from response.iter_lines()
        except httpx.TimeoutException as error:
            raise MiniMaxTimeoutError(
                f"Request to {endpoint} timed out after {self.timeout}s"
            ) from error
        except httpx.HTTPStatusError as error:
            raise MiniMaxAPIError(
                message=error.response.text,
                code=f"http_{error.response.status_code}",
                status_code=error.response.status_code,
            ) from error
        except httpx.RequestError as error:
            raise MiniMaxAPIError(message=str(error)) from error

    # Convenience methods
    def generate_video(self, **kwargs: Any) -> dict[str, Any]:
        """Generate video using the videos endpoint."""
        return self.request("/minimax/videos", kwargs)

    def query_task(self, **kwargs: Any) -> dict[str, Any]:
        """Query task status using the tasks endpoint."""
        return self.request("/minimax/tasks", kwargs)


def get_client(token: str | None = None) -> MiniMaxClient:
    """Get a MiniMaxClient instance, optionally overriding the token."""
    if token:
        return MiniMaxClient(api_token=token)
    return MiniMaxClient()
