import json

from specdesk.stream import StreamEvent, parse_line


def test_init_line_gives_session() -> None:
    line = '{"type":"system","subtype":"init","session_id":"abc","cwd":"..."}'
    assert parse_line(line) == StreamEvent("session", session_id="abc")


def test_text_delta_gives_text() -> None:
    line = (
        '{"type":"stream_event","event":{"type":"content_block_delta","index":0,'
        '"delta":{"type":"text_delta","text":"Cztery"}},"session_id":"abc"}'
    )
    assert parse_line(line) == StreamEvent("text", text="Cztery")
    for text in ("", "zażółć 🎉"):
        raw = line.replace('"Cztery"', json.dumps(text, ensure_ascii=False))
        assert parse_line(raw) == StreamEvent("text", text=text)


def test_rate_limit_event_gives_usage() -> None:
    line = (
        '{"type":"rate_limit_event","rate_limit_info":{"status":"allowed","unifiedWindows":{'
        '"five_hour":{"utilization":0.34,"resetsAt":1796473800,"status":"allowed"},'
        '"seven_day":{"utilization":0.14,"resetsAt":1796979600,"status":"allowed"}}}}'
    )
    assert parse_line(line) == StreamEvent("usage", five_hour=0.34, seven_day=0.14, resets_at=1796473800)

    data = json.loads(line)
    del data["rate_limit_info"]["unifiedWindows"]["five_hour"]
    assert parse_line(json.dumps(data)) == StreamEvent("usage", seven_day=0.14)

    data = json.loads(line)
    del data["rate_limit_info"]["unifiedWindows"]["seven_day"]
    assert parse_line(json.dumps(data)) == StreamEvent("usage", five_hour=0.34, resets_at=1796473800)


def test_result_line_gives_result() -> None:
    line = (
        '{"type":"result","subtype":"success","is_error":false,"result":"Cztery",'
        '"session_id":"abc","total_cost_usd":0.069}'
    )
    assert parse_line(line) == StreamEvent("result", text="Cztery", session_id="abc", cost_usd=0.069)
    bare = '{"type":"result","is_error":true,"session_id":"abc"}'
    assert parse_line(bare) == StreamEvent("result", session_id="abc", is_error=True)


def test_noise_and_invalid_lines_give_none() -> None:
    lines = [
        '{"type":"system","subtype":"hook_started"}',
        '{"type":"assistant","message":{}}',
        '{"type":"stream_event","event":{"type":"message_start"}}',
        '{"type":"stream_event","event":{"type":"content_block_stop","index":0}}',
        '{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"input_json_delta"}}}',
        "{}",
        "",
        "   \n",
        "not json",
        '{"type":',
        "[1,2]",
        '"result"',
        "42",
        "null",
        "[" * 100_000,
    ]
    for line in lines:
        assert parse_line(line) is None, line[:80]


def test_wrong_types_are_treated_as_absent() -> None:
    assert parse_line('{"type":"system","subtype":"init","session_id":5}') == StreamEvent("session")
    delta = '{"type":"stream_event","event":{"type":"content_block_delta","delta":{"type":"text_delta","text":7}}}'
    assert parse_line(delta) == StreamEvent("text")
    assert parse_line('{"type":"stream_event","event":"x"}') is None
    usage = (
        '{"type":"rate_limit_event","rate_limit_info":{"unifiedWindows":{'
        '"five_hour":{"utilization":"0.34","resetsAt":"soon"},"seven_day":{"utilization":true}}}}'
    )
    assert parse_line(usage) == StreamEvent("usage")
    assert parse_line('{"type":"rate_limit_event","rate_limit_info":[]}') == StreamEvent("usage")
    result = '{"type":"result","result":null,"session_id":[],"total_cost_usd":"1","is_error":"false"}'
    assert parse_line(result) == StreamEvent("result")
    huge = '{"type":"result","total_cost_usd":1' + "0" * 400 + "}"
    assert parse_line(huge) == StreamEvent("result")
