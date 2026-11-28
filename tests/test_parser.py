"""Tests for number parsing, fuzzy payee matching, intent extraction, and PIN/OTP guard."""

from __future__ import annotations

import json
from pathlib import Path

from app.nlu.numbers import extract_amount
from app.nlu.parser import parse_utterance

_TEST_SET_PATH = Path(__file__).with_name("test_set.json")


def test_number_parsing_variants() -> None:
    assert extract_amount("Ramesh ko 500 bhejo") == 500
    assert extract_amount("Ramesh ko paanch sau bhejo") == 500
    assert extract_amount("रमेशला पाचशे रुपये पाठवा") == 500
    assert extract_amount("आत्ताच राहुलला ८००० रुपये पाठवा") == 8000
    assert extract_amount("Send five thousand to Ramesh") == 5000
    assert extract_amount("5 hazaar bhejo") == 5000


def test_fuzzy_payee_match() -> None:
    res = parse_utterance("Rameesh ko 500 bhejo")
    assert res["entities"]["payee"] == "Ramesh"
    assert res["entities"]["payee_known"] is True


def test_lowercase_unknown_payee_extraction() -> None:
    res = parse_utterance("suresh ko 8000 bhejo")
    assert res["entities"]["payee"] == "Suresh"
    assert res["entities"]["payee_known"] is False
    assert res["entities"]["amount"] == 8000


def test_pin_otp_digits_detected() -> None:
    res = parse_utterance("Mera OTP 482910 hai")
    assert res["pin_otp_detected"] is True


def test_expected_intents_and_amounts_in_test_set() -> None:
    data = json.loads(_TEST_SET_PATH.read_text(encoding="utf-8"))
    for case in data["cases"]:
        res = parse_utterance(case["text"])
        if "expect_intent" in case:
            assert res["intent"] == case["expect_intent"], f"{case['id']} intent mismatch"
        if "expect_amount" in case:
            assert res["entities"]["amount"] == case["expect_amount"], f"{case['id']} amount mismatch"
