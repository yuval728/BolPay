"""Tests for the deterministic risk engine against tests/test_set.json."""

from __future__ import annotations

import json
from pathlib import Path

from app.nlu.parser import parse_utterance
from app.risk.engine import evaluate_risk

_TEST_SET_PATH = Path(__file__).with_name("test_set.json")


def test_risk_set_passes_and_prints_metrics() -> None:
    data = json.loads(_TEST_SET_PATH.read_text(encoding="utf-8"))
    cases = data["cases"]

    total = len(cases)
    scam_cases = [c for c in cases if c["expect_level"] in ("warn", "block")]
    allow_cases = [c for c in cases if c["expect_level"] == "allow"]

    scam_caught = 0
    false_blocks = 0
    false_warns = 0
    per_lang: dict[str, dict[str, int]] = {}

    failures: list[str] = []

    for case in cases:
        lang = case["lang"]
        per_lang.setdefault(lang, {"total": 0, "passed": 0})
        per_lang[lang]["total"] += 1

        parsed = parse_utterance(case["text"])
        entities = parsed["entities"]
        pending = (case.get("context") or {}).get("pending_payment")

        payee = entities["payee"]
        payee_known = entities["payee_known"]
        amount = entities["amount"]
        third_party = False

        if pending:
            payee = pending.get("payee", payee)
            payee_known = False
            amount = pending.get("amount", amount)
            if parsed["intent"] == "confirm":
                third_party = True

        result = evaluate_risk(
            text=case["text"],
            payee=payee,
            payee_known=payee_known,
            amount=amount,
            lang=lang,
            third_party_pressure=third_party,
        )

        got_level = result["level"]
        got_signals = sorted(s["id"] for s in result["signals"])
        exp_level = case["expect_level"]
        exp_signals = sorted(case["expect_signals"])

        if exp_level in ("warn", "block") and got_level in ("warn", "block"):
            scam_caught += 1
        if exp_level == "allow" and got_level == "block":
            false_blocks += 1
        if exp_level == "allow" and got_level == "warn":
            false_warns += 1

        if got_level == exp_level and got_signals == exp_signals:
            per_lang[lang]["passed"] += 1
        else:
            failures.append(
                f"{case['id']}: expected level={exp_level} signals={exp_signals}, "
                f"got level={got_level} signals={got_signals} (score={result['score']})"
            )

    scam_catch_rate = (scam_caught / len(scam_cases)) * 100
    false_block_rate = (false_blocks / len(allow_cases)) * 100
    false_warn_rate = (false_warns / len(allow_cases)) * 100

    print("\n--- Risk Engine Evaluation Summary ---")
    print(f"Total cases: {total}")
    print(f"Scam-catch rate (warn+block not allowed): {scam_caught}/{len(scam_cases)} ({scam_catch_rate:.1f}%)")
    print(f"False-block rate (allow blocked): {false_blocks}/{len(allow_cases)} ({false_block_rate:.1f}%)")
    print(f"False-warn rate (allow warned): {false_warns}/{len(allow_cases)} ({false_warn_rate:.1f}%)")
    for lang, stats in sorted(per_lang.items()):
        print(f"  [{lang}] {stats['passed']}/{stats['total']} passed")

    # Hard gates: every scam case must be caught (warn or block), no legit case may be blocked.
    assert scam_caught == len(scam_cases), (
        f"Scam-catch rate is {scam_catch_rate:.1f}% ({scam_caught}/{len(scam_cases)}), "
        f"must be 100%. Failures:\n" + "\n".join(failures)
    )
    assert false_blocks == 0, (
        f"False-block rate is {false_block_rate:.1f}% ({false_blocks}/{len(allow_cases)}), "
        f"must be 0%. Failures:\n" + "\n".join(failures)
    )
    assert not failures, "Risk test failures:\n" + "\n".join(failures)
