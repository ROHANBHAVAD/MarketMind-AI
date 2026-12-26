import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.data.angel_client import AngelOneProvider


async def main():
    provider = AngelOneProvider()
    await provider.authenticate()
    print("ANGEL_ONE_AUTH_OK")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print(f"ANGEL_ONE_AUTH_FAILED: {type(exc).__name__}: {exc}")
