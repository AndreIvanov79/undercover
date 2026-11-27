"""Put the database back to the start: uv run -m backend.reset"""

from backend.db import database_path, initialize

if __name__ == "__main__":
    initialize(reset=True)
    print(f"Reset {database_path()}")
