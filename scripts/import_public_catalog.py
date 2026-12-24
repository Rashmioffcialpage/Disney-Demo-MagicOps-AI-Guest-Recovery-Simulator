"""Cache public attraction metadata locally; never infer booking capacity."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "storage/public_catalog.sqlite3"
BASE = "https://api.themeparks.wiki/v1"


def fetch(path):
    request = Request(
        BASE + path,
        headers={
            "Accept": "application/json",
            "User-Agent": "MagicOpsAI-PortfolioDemo/0.1",
        },
    )
    with urlopen(request, timeout=20) as response:
        raw = response.read(5_000_001)
    if len(raw) > 5_000_000:
        raise ValueError("Provider response exceeds the demo limit.")
    return json.loads(raw)


def main():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DATABASE)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS catalog_snapshots (
                park_id TEXT PRIMARY KEY,
                park_name TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                source_url TEXT NOT NULL,
                entities_json TEXT NOT NULL
            )
        """)
        conn.commit()

        previous = conn.execute(
            """
            SELECT fetched_at, entities_json FROM catalog_snapshots
            WHERE park_name = ?
            ORDER BY fetched_at DESC LIMIT 1
            """,
            ("Magic Kingdom Park",),
        ).fetchone()

        if previous:
            fetched_at = datetime.fromisoformat(previous[0])
            if datetime.now(timezone.utc) - fetched_at < timedelta(hours=4):
                records = json.loads(previous[1])
                print(f"Using cached catalog: {len(records)} attractions.")
                print("No external request made.")
                return

        destinations = fetch("/destinations")["destinations"]
        parks = [
            park
            for destination in destinations
            for park in destination.get("parks", [])
        ]
        matches = [
            park for park in parks
            if park["name"].casefold() in {
                "magic kingdom", "magic kingdom park"
            }
        ]
        if len(matches) != 1:
            raise ValueError("Could not uniquely identify Magic Kingdom.")

        park = matches[0]
        path = "/entity/" + quote(park["id"], safe="") + "/children"
        response = fetch(path)

        children = response.get("children")
        if not isinstance(children, list):
            raise ValueError("Provider returned an unexpected catalog format.")

        records = []
        seen = set()
        for entity in children:
            if entity.get("entityType") != "ATTRACTION":
                continue
            entity_id = entity.get("id")
            name = entity.get("name")
            if not isinstance(entity_id, str) or not isinstance(name, str):
                raise ValueError("Attraction metadata is incomplete.")
            if entity_id in seen:
                raise ValueError("Provider returned duplicate attraction IDs.")
            seen.add(entity_id)
            records.append({
                "source_id": entity_id,
                "name": name,
                "entity_type": "ATTRACTION",
            })

        if not records:
            raise ValueError("No attractions returned; existing cache preserved.")

        fetched_at = datetime.now(timezone.utc).isoformat()
        with conn:
            conn.execute(
                """
                INSERT INTO catalog_snapshots
                    (park_id, park_name, fetched_at, source_url, entities_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(park_id) DO UPDATE SET
                    park_name = excluded.park_name,
                    fetched_at = excluded.fetched_at,
                    source_url = excluded.source_url,
                    entities_json = excluded.entities_json
                """,
                (
                    park["id"],
                    "Magic Kingdom Park",
                    fetched_at,
                    BASE + path,
                    json.dumps(records, ensure_ascii=False),
                ),
            )

    print(f"PASS — Cached {len(records)} public attraction records.")
    print("Database:", DATABASE)
    print("Retrieved at:", fetched_at)
    print("Sample attractions:")
    for record in records[:3]:
        print(" -", record["name"])
    print("Powered by ThemeParks.wiki — https://themeparks.wiki")
    print("No guest data, capacity, prices, or booking eligibility imported.")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        raise SystemExit(
            f"Provider returned HTTP {error.code}; no fallback data invented."
        )
    except (URLError, TimeoutError, ValueError, KeyError) as error:
        raise SystemExit(f"Catalog import stopped: {error}")
