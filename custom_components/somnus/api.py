"""Minimal async client for the Somnus Lab Sleep Pad Local HTTP API (v0.1.0 Beta).

Endpoints used, and nothing else:

    GET  /api/state      -> {"side0": {...}, "side1": {...}, "error": bool}
    POST /api/power      -> body {"sideN": {"is_on": bool}}
    POST /api/target_t   -> body {"sideN": {"target_t": float}}   (Celsius)

Each POST carries exactly one side. In single-zone ("One Bed") mode the
caller must never write side1: the API spec calls that undefined.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT, SIDE_0, SIDE_1


class SomnusError(Exception):
    """Base error for the Somnus client."""


class SomnusConnectionError(SomnusError):
    """The pad could not be reached (network error, timeout)."""


class SomnusInvalidResponse(SomnusError):
    """The pad answered, but not with a Somnus /api/state body."""


@dataclass(frozen=True, slots=True)
class SomnusSide:
    """State of one side of the pad."""

    is_on: bool
    target_t: float
    current_t: float | None  # null before the pad's first sensor reading
    water_low: bool


@dataclass(frozen=True, slots=True)
class SomnusState:
    """Parsed GET /api/state response."""

    sides: tuple[SomnusSide, SomnusSide]
    error: bool
    raw: dict[str, Any]

    def side(self, index: int) -> SomnusSide:
        """Return side 0 or side 1."""
        return self.sides[index]


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_side(obj: Any, key: str) -> SomnusSide:
    if not isinstance(obj, dict):
        raise SomnusInvalidResponse(f"'{key}' missing or not an object")
    is_on = obj.get("is_on")
    target = obj.get("target_t")
    if not isinstance(is_on, bool):
        raise SomnusInvalidResponse(f"'{key}.is_on' missing or not a bool")
    if not _is_number(target):
        raise SomnusInvalidResponse(f"'{key}.target_t' missing or not a number")
    current = obj.get("current_t")
    return SomnusSide(
        is_on=is_on,
        target_t=float(target),
        current_t=float(current) if _is_number(current) else None,
        water_low=obj.get("is_wl_low") is True,
    )


def parse_state(data: Any) -> SomnusState:
    """Validate and parse a /api/state body. Raises SomnusInvalidResponse."""
    if not isinstance(data, dict):
        raise SomnusInvalidResponse("response is not a JSON object")
    return SomnusState(
        sides=(_parse_side(data.get("side0"), "side0"), _parse_side(data.get("side1"), "side1")),
        error=data.get("error") is True,
        raw=data,
    )


def _side_key(side: int) -> str:
    if side not in (SIDE_0, SIDE_1):
        raise ValueError(f"side must be 0 or 1, got {side!r}")
    return f"side{side}"


class SomnusClient:
    """Talks to one pad over plain HTTP on the local network."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int) -> None:
        """Initialise with HA's shared aiohttp session."""
        self._session = session
        self._base_url = f"http://{host}:{port}"

    async def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        url = f"{self._base_url}{path}"
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.request(method, url, json=body) as resp:
                    if resp.status >= 400:
                        raise SomnusInvalidResponse(f"{method} {path} returned HTTP {resp.status}")
                    try:
                        return await resp.json(content_type=None)
                    except ValueError as err:
                        raise SomnusInvalidResponse(f"{method} {path} did not return JSON") from err
        except TimeoutError as err:
            raise SomnusConnectionError(f"timeout talking to {self._base_url}") from err
        except aiohttp.ClientError as err:
            raise SomnusConnectionError(f"cannot reach {self._base_url}: {err}") from err

    async def async_get_state(self) -> SomnusState:
        """GET /api/state."""
        return parse_state(await self._request("GET", "/api/state"))

    async def async_set_power(self, side: int, on: bool) -> None:
        """POST /api/power for one side."""
        await self._request("POST", "/api/power", {_side_key(side): {"is_on": bool(on)}})

    async def async_set_target(self, side: int, temp_c: float) -> None:
        """POST /api/target_t for one side, Celsius, rounded to 0.1."""
        await self._request(
            "POST", "/api/target_t", {_side_key(side): {"target_t": round(float(temp_c), 1)}}
        )
