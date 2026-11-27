import json
from unittest.mock import patch
import watchdog


class DummyResponse:
    def __init__(self, code):
        self.status_code = code


def test_http_500_gives_ko_and_exit_1(tmp_path, caplog):
    cfg = tmp_path / "targets.yaml"
    out = tmp_path / "report.json"
    cfg.write_text(
        "targets:\n"
        "  - name: api-flaky\n"
        "    host: 127.0.0.1\n"
        "    port: 8000\n"
        '    health_url: "http://127.0.0.1:8000/flaky"\n',
        encoding="utf-8",
    )

    with caplog.at_level("INFO"), patch(
        "watchdog.check_port", return_value=(True, 3)
    ), patch("watchdog.requests.get", return_value=DummyResponse(500)):
        rc = watchdog.main([str(cfg), "-o", str(out)])

    assert rc == 1
    assert "api-flaky: KO" in caplog.text
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == [{"name": "api-flaky", "ok": False, "ms": 3}]


def test_bad_yaml_returns_2(tmp_path, caplog):
    bad = tmp_path / "bad.yaml"
    bad.write_text("pas_de_targets: true\n", encoding="utf-8")

    with caplog.at_level("ERROR"):
        rc = watchdog.main([str(bad)])

    assert rc == 2
    assert "ERROR" in caplog.text