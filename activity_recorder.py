import json


def parse_entry(line: str) -> dict:
    """Read one Ubuntu journal entry and return its main details."""
    entry = json.loads(line)

    return {
        "timestamp_us": int(entry["__REALTIME_TIMESTAMP"]),
        "source": entry.get("SYSLOG_IDENTIFIER", "unknown"),
        "message": entry["MESSAGE"],
        "cursor": entry["__CURSOR"],
    }