from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.config.messages import ERRORS


class AppError(Exception):
    """Business error. `key` indexes api.config.messages.ERRORS; services never build HTTP responses."""

    def __init__(self, key: str, status: int = 400, **params) -> None:
        self.key = key
        self.status = status
        self.params = params
        super().__init__(key)

    @property
    def message(self) -> str:
        return ERRORS[self.key].format(**self.params)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _handle(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse({"detail": exc.message, "code": exc.key}, status_code=exc.status)
