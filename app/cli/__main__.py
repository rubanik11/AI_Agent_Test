"""Minimal CLI for interacting with the AI Document Agent API."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import httpx
import typer


app = typer.Typer(help="CLI utilities for the AI Document Agent")


def _headers(api_key: Optional[str]) -> dict[str, str]:
    headers: dict[str, str] = {}
    if api_key:
        headers["X-API-Key"] = api_key
    return headers


@app.command()
def ingest(
    file_path: Path = typer.Argument(..., exists=True, readable=True),
    base_url: str = typer.Option("http://localhost:8080", help="Base URL of the running API"),
    api_key: Optional[str] = typer.Option(None, help="API key if required"),
):
    async def _run() -> None:
        async with httpx.AsyncClient(base_url=base_url, headers=_headers(api_key)) as client:
            with file_path.open("rb") as handle:
                files = {"file": (file_path.name, handle, "application/octet-stream")}
                response = await client.post("/ingest", files=files)
                response.raise_for_status()
                typer.echo(response.json())

    asyncio.run(_run())


@app.command()
def chat(
    message: str = typer.Argument(..., help="User message"),
    session_id: Optional[str] = typer.Option(None, help="Conversation session identifier"),
    base_url: str = typer.Option("http://localhost:8080"),
    api_key: Optional[str] = typer.Option(None),
):
    async def _run() -> None:
        payload = {
            "messages": [{"role": "user", "content": message}],
        }
        if session_id:
            payload["session_id"] = session_id
        async with httpx.AsyncClient(base_url=base_url, headers=_headers(api_key)) as client:
            response = await client.post("/chat", json=payload)
            response.raise_for_status()
            typer.echo(response.json())

    asyncio.run(_run())


if __name__ == "__main__":  # pragma: no cover
    app()
