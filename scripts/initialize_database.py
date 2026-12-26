import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.database import engine, Base

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Database initialized")
