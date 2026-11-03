"""Temporary helper for endpoints that are declared but not implemented yet."""

from typing import NoReturn

from fastapi import HTTPException, status


def not_implemented() -> NoReturn:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented")
