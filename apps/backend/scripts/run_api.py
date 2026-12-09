"""Platform-safe Uvicorn runner ensuring psycopg3 async compatibility on Windows & Linux."""

from __future__ import annotations

import asyncio
import selectors
import sys

import uvicorn


def main() -> None:
    """Start Uvicorn using SelectorEventLoop on Windows so psycopg3 async pools work cleanly."""
    config = uvicorn.Config(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="info",
    )
    server = uvicorn.Server(config)
    if sys.platform == "win32":
        asyncio.run(
            server.serve(),
            loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()),
        )
    else:
        asyncio.run(server.serve())


if __name__ == "__main__":
    main()
