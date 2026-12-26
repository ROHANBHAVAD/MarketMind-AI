import csv
import json
from functools import lru_cache
from pathlib import Path
import aiohttp
from ..config import get_settings

UNIVERSE_FILE = Path(__file__).resolve().parents[2] / "config" / "nse_universe.csv"


def master_file() -> Path:
    return get_settings().instrument_master_path


@lru_cache(maxsize=2)
def _nse_symbol_tokens(path: str, modified_ns: int) -> dict[str, str]:
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    tokens: dict[str, str] = {}
    for record in records:
        if str(record.get("exch_seg", "")).upper() != "NSE":
            continue
        token = str(record.get("token", ""))
        symbol = str(record.get("symbol", "")).upper()
        name = str(record.get("name", "")).upper()
        if token and symbol:
            tokens[symbol] = token
        if token and name:
            tokens.setdefault(name, token)
    return tokens
DEFAULT_UNIVERSE = ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "SBIN", "ITC", "LT", "AXISBANK", "BHARTIARTL"]


def load_universe() -> list[str]:
    if not UNIVERSE_FILE.exists():
        return DEFAULT_UNIVERSE
    with UNIVERSE_FILE.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        field = "symbol" if "symbol" in (reader.fieldnames or []) else None
        if not field:
            return DEFAULT_UNIVERSE
        return [row[field].strip().upper() for row in reader if row.get(field, "").strip()]


async def download_angel_master() -> list[dict]:
    url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    timeout = aiohttp.ClientTimeout(total=180)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url) as response:
            if response.status != 200:
                raise RuntimeError(f"Angel instrument master download failed: HTTP {response.status}")
            records = await response.json()
    destination = master_file()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(records), encoding="utf-8")
    _nse_symbol_tokens.cache_clear()
    return records


def resolve_nse_token(symbol: str) -> str:
    source = master_file()
    if not source.exists():
        raise RuntimeError("NSE instrument master is missing. Download it before live candle requests.")
    name = symbol.upper()
    token_map = _nse_symbol_tokens(str(source), source.stat().st_mtime_ns)
    token = token_map.get(name) or token_map.get(f"{name}-EQ")
    if not token:
        raise RuntimeError(f"NSE instrument token not found for {symbol}")
    return token
