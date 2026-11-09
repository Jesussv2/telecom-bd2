"""Servidor propio con apagado cooperativo solicitado por su supervisor."""

import argparse
import asyncio
import os
from pathlib import Path
import uvicorn


async def serve(port, factory="web_api.server:create_app"):
    server = uvicorn.Server(
        uvicorn.Config(factory, factory=True, host="127.0.0.1", port=port, access_log=False)
    )
    request = Path(os.environ["TELECOM_STOP_REQUEST"])

    async def watch():
        while not server.should_exit:
            if request.exists():
                server.should_exit = True
                return
            await asyncio.sleep(0.2)

    watcher = asyncio.create_task(watch())
    try:
        await server.serve()
    finally:
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise ValueError("Puerto inválido.")
    factory = (
        "tests_support.load_server:create_app"
        if os.environ.get("TELECOM_LOAD_PROFILE") == "1"
        else "web_api.server:create_app"
    )
    asyncio.run(serve(args.port, factory))
