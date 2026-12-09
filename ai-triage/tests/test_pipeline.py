"""Run: python -m pytest tests -q   (from the order-support-lab-ai-triage folder)"""
import json
import os
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_triage.parser import parse_lines  # noqa: E402
from eval.evaluate import evaluate  # noqa: E402
from eval.synth_logs import default_incidents, gen  # noqa: E402

README_LINES = [
    "2026-11-24 11:45:44.008 ERROR [05bee14a] orders - payment_failed order_id=214 provider=MockPay error=gateway_timeout timeout_ms=5000",
    "2026-11-24 11:45:44.010 ERROR [05bee14a] http - http_request method=POST path=/api/orders/214/pay status=502 duration_ms=5010 user=priya",
]


def test_parses_readme_example():
    ev = list(parse_lines(README_LINES))
    assert ev[0].request_id == "05bee14a" and ev[0].event == "payment_failed"
    assert ev[1].status == 502 and ev[1].duration_ms == 5010


def test_stack_trace_attached():
    ev = list(parse_lines([README_LINES[0], "java.lang.RuntimeException: boom", "\tat x.y(Z.java:1)"]))
    assert len(ev) == 1 and len(ev[0].extra) == 2


@pytest.fixture
def synth(tmp_path):
    start = datetime(2026, 11, 24, 9, 0)
    incs = default_incidents(start)
    log = tmp_path / "s.log"
    log.write_text("\n".join(gen(start, 6, incs)) + "\n")
    labels = tmp_path / "l.json"
    labels.write_text(json.dumps([{**i, "start": i["start"].isoformat(), "end": i["end"].isoformat()} for i in incs]))
    return str(log), str(labels)


def test_rules_baseline_finds_all_synthetic_incidents(synth):
    res = evaluate(*synth)
    assert res["recall"] == 1.0 and res["precision"] == 1.0
    assert res["classification_accuracy"] == 1.0


FAKE = {"category": "PAYMENT_GATEWAY", "confidence": 0.9, "priority": "P2", "title": "t",
        "impact": "i", "evidence": ["e"], "probable_cause": "c", "next_steps": ["s"],
        "runbook": "RB-03", "escalate_to": "payment_provider"}


def _fake_post(calls, reply):
    def post(url, payload, headers, timeout=300):
        calls.append({"url": url, "payload": payload, "headers": headers})
        r = reply(len(calls))
        if isinstance(r, Exception):
            raise r
        if "/api/chat" in url:  # Ollama shape
            return {"message": {"content": r}}
        return {"choices": [{"message": {"content": r}}]}  # OpenAI-compatible shape
    return post


def test_ollama_request_shape(synth, monkeypatch):
    """Local Ollama: schema-constrained request, no key, toggles hidden. No network used."""
    import ai_triage.llm as llm
    from ai_triage.cli import run

    calls = []
    monkeypatch.setattr(llm, "_post_json", _fake_post(calls, lambda n: json.dumps(FAKE)))
    out = run(synth[0], use_llm=True, provider="ollama")
    assert len(out) == 4 and out[0]["report"]["source"] == "ollama:llama3.2:3b"
    c = calls[0]
    assert c["url"] == "http://localhost:11434/api/chat"
    assert c["payload"]["format"]["title"] == "TriageReport" and c["headers"] == {}
    assert all("fault_toggled" not in json.dumps(x["payload"]["messages"][1]) for x in calls)


def test_groq_needs_free_key_and_uses_json_mode(synth, monkeypatch):
    import ai_triage.llm as llm
    from ai_triage.cli import run

    calls = []
    monkeypatch.setattr(llm, "_post_json", _fake_post(calls, lambda n: "```json\n" + json.dumps(FAKE) + "\n```"))
    monkeypatch.setenv("GROQ_API_KEY", "test")
    out = run(synth[0], use_llm=True, provider="groq")
    assert out[0]["report"]["source"].startswith("groq:")
    assert calls[0]["payload"]["response_format"] == {"type": "json_object"}
    assert calls[0]["headers"]["Authorization"] == "Bearer test"


def test_bad_json_retries_then_falls_back_to_rules(synth, monkeypatch):
    import ai_triage.llm as llm
    from ai_triage.cli import run

    calls = []
    monkeypatch.setattr(llm, "_post_json", _fake_post(calls, lambda n: "not json"))
    out = run(synth[0], use_llm=True, provider="ollama")
    assert len(calls) == 8  # 4 incidents x (1 try + 1 retry)
    assert all(r["report"]["source"].startswith("rules (LLM failed") for r in out)
    assert out[1]["report"]["category"] == "PAYMENT_GATEWAY"


def test_default_is_groq_and_network_error_falls_back(synth, monkeypatch):
    import ai_triage.llm as llm
    from ai_triage.cli import run

    calls = []
    monkeypatch.delenv("TRIAGE_PROVIDER", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(llm, "_post_json", _fake_post(calls, lambda n: ConnectionRefusedError("refused")))
    out = run(synth[0], use_llm=True)
    assert "api.groq.com" in calls[0]["url"]
    assert len(calls) == 4 and "ConnectionRefusedError" in out[0]["report"]["source"]


def test_missing_free_key_falls_back_without_crashing(synth, monkeypatch):
    import ai_triage.llm as llm
    from ai_triage.cli import run

    calls = []
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_post_json", _fake_post(calls, lambda n: json.dumps(FAKE)))
    out = run(synth[0], use_llm=True, provider="groq")
    assert calls == [] and "GROQ_API_KEY" in out[0]["report"]["source"]


def test_hard_scenarios_rules_baseline(tmp_path):
    """v2 eval: rules get the known faults, miss the new fault and the look-alike."""
    from eval.hard_eval import evaluate_dir, summary
    from eval.hard_scenarios import write_all

    write_all(str(tmp_path))
    rows = {r["scenario"]: r for r in evaluate_dir(str(tmp_path))}
    assert rows["s8_noisy_no_incident"]["false_alarms"] == 0
    assert rows["s4_disk_full_new"]["predicted"] == "DB_ERROR"       # rules are fooled
    assert rows["s5_login_bruteforce"]["predicted"] == "SHORT_SESSION"  # rules are fooled
    assert summary(list(rows.values()))["correct"] == 6
