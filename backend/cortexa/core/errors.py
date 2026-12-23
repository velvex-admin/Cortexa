"""Errors whose text is written for the owner, not for a programmer."""

from __future__ import annotations


class CortexaError(Exception):
    status = 400

    def __init__(self, message: str, **detail: object) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


class NotFound(CortexaError):
    status = 404


class Conflict(CortexaError):
    status = 409


class NoData(CortexaError):
    """The honest answer is that there is no data."""

    status = 422


class Unavailable(CortexaError):
    """Something needed is not installed or not reachable just now."""

    status = 503
