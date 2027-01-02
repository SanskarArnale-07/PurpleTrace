import json

from activity_recorder import parse_entry


def test_parse_entry_reads_all_four_fields():
    entry = {
        "__REALTIME_TIMESTAMP": "1234567",
        "SYSLOG_IDENTIFIER": "systemd",
        "MESSAGE": "Test entry",
        "__CURSOR": "test-1",
    }

    result = parse_entry(json.dumps(entry))

    assert result == {
        "timestamp_us": 1234567,
        "source": "systemd",
        "message": "Test entry",
        "cursor": "test-1",
    }


def test_parse_entry_uses_unknown_when_source_is_missing():
    entry = {
        "__REALTIME_TIMESTAMP": "1234567",
        "MESSAGE": "Test entry",
        "__CURSOR": "test-2",
    }

    result = parse_entry(json.dumps(entry))

    assert result["source"] == "unknown"