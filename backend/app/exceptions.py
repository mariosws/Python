from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from jose import JWTError
from loguru import logger
from sqlalchemy.exc import IntegrityError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(JWTError)
    async def jwt_error_handler(request: Request, exc: JWTError):
        return JSONResponse(status_code=401, content={"detail": "Invalid or expired token"})

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        msg = str(exc.orig) if exc.orig else str(exc)
        if "UNIQUE" in msg.upper():
            field = "username or email"
            if "username" in msg:
                field = "username"
            elif "email" in msg:
                field = "email"
            return JSONResponse(
                status_code=409,
                content={"detail": f"A record with that {field} already exists"},
            )
        return JSONResponse(status_code=409, content={"detail": "Database constraint violation"})

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        if isinstance(exc, HTTPException):
            raise exc
        logger.exception("unhandled_error", path=request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})
