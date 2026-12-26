import pandas as pd


def is_data_sufficient(frame: pd.DataFrame, minimum_rows: int = 50) -> bool:
    if frame is None or frame.empty:
        return False
    if len(frame) < minimum_rows:
        return False
    if frame["close"].isna().any() or (frame["close"] <= 0).any():
        return False
    latest = pd.Timestamp(frame["timestamp"].iloc[-1])
    if latest.tzinfo is None:
        latest = latest.tz_localize("Asia/Kolkata")
    age = pd.Timestamp.now(tz="Asia/Kolkata") - latest
    return age <= pd.Timedelta(days=7)
