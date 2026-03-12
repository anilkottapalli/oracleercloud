from __future__ import annotations

import typer
from rich import print

from app.agent import build_runtime

app = typer.Typer(help="Oracle ERP Cloud agent CLI")


@app.command()
def ask(question: str) -> None:
    runtime = build_runtime()
    answer = runtime.ask(question)
    print(answer)


if __name__ == "__main__":
    app()
