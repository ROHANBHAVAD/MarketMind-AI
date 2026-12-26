import sys
import asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.config import get_settings
from app.data.instrument_master import download_angel_master

if __name__ == "__main__":
    settings = get_settings()
    if settings.data_mode != "live":
        print("Set DATA_MODE=live before downloading the live instrument master.")
    elif not settings.angel_api_key:
        print("Angel One credentials are not configured.")
    else:
        records = asyncio.run(download_angel_master())
        print(f"Downloaded {len(records)} instrument-master records.")
