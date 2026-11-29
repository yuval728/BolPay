"""Backend-authoritative dialog state machine for Bolo Pay."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from app.dialog.models import (
    EntitiesModel,
    PaymentModel,
    ReplyModel,
    RiskModel,
    TurnRequest,
    TurnResponse,
)
from app.family.alerts import alert_store
from app.mock import BALANCE_INR, BILLS
from app.nlu.parser import parse_utterance
from app.payment.upi import prepare_payment
from app.risk.engine import evaluate_risk


@dataclass
class SessionState:
    state: str = "IDLE"
    ask: str = "none"
    pending_payment: dict[str, Any] | None = None
    last_risk: dict[str, Any] | None = None
    last_text: str = ""
    language: str = "hi"
    completed_payment: dict[str, Any] | None = None


_SESSIONS: dict[str, SessionState] = {}


def get_session(session_id: str) -> SessionState:
    if session_id not in _SESSIONS:
        _SESSIONS[session_id] = SessionState()
    return _SESSIONS[session_id]


def reset_sessions() -> None:
    _SESSIONS.clear()


def _clear_payment(session: SessionState) -> None:
    session.pending_payment = None
    session.completed_payment = None
    session.last_risk = None
    session.ask = "none"


def _cancel_response(session: SessionState, lang: str, language: str) -> TurnResponse:
    _clear_payment(session)
    session.state = "CANCEL"
    text = (
        "ठीक आहे, पेमेंट रद्द केले आहे."
        if lang == "mr"
        else "Okay, the payment has been cancelled."
        if lang == "en"
        else "Theek hai, payment cancel kar di gayi hai."
    )
    return TurnResponse(
        intent="deny", entities=EntitiesModel(), language=language,
        risk=RiskModel(), reply=ReplyModel(text=text, lang=lang, ask="none"),
        state="CANCEL", payment=PaymentModel(),
    )


def _resolve_lang(detected: str, lang_hint: str) -> str:
    if lang_hint in ("hi", "mr", "en"):
        return lang_hint
    if detected in ("hi", "mr", "en"):
        return detected
    return "hi"


def _readback_text(payee: str, amount: int, lang: str, bill_type: str | None = None) -> str:
    due_str = ""
    if bill_type and bill_type in BILLS:
        due = BILLS[bill_type]["due_in_days"]
        if lang == "mr":
            due_str = f" ({due} दिवसांत देय)"
        elif lang == "en":
            due_str = f" (due in {due} days)"
        else:
            due_str = f" ({due} din mein due)"

    if lang == "mr":
        return f"{payee} साठी {amount} रुपये{due_str} पाठवू का? हो किंवा नाही बोला."
    if lang == "en":
        return f"Should I prepare a payment of Rs {amount} to {payee}{due_str}? Please say Yes or No."
    return f"{payee} ko {amount} rupaye{due_str} bhejun? Haan ya na boliye."


def _phone_pressure_question(reason: str, lang: str) -> str:
    if lang == "mr":
        return f"{reason} कोणी फोनवर तुम्हाला पैसे पाठवायला सांगत आहे का?"
    if lang == "en":
        return f"{reason} Is someone on the phone telling you to make this payment?"
    return f"{reason} Kya koi phone par aapko payment karne ko bol raha hai?"


def _second_confirm_text(payee: str, amount: int, lang: str) -> str:
    if lang == "mr":
        return f"खात्री करा: {payee} यांना {amount} रुपये पाठवायचे का? हो किंवा नाही बोला."
    if lang == "en":
        return f"Please confirm again: send Rs {amount} to {payee}? Say Yes or No."
    return f"Dobara confirm karein: {payee} ko {amount} rupaye bhejne hain? Haan ya na boliye."


def _block_text(reason: str, lang: str) -> str:
    if lang == "mr":
        return f"ही पेमेंट थांबवली आहे. {reason} कुटुंबाला सूचना पाठवली आहे."
    if lang == "en":
        return f"This payment is blocked for your safety. {reason} Your family has been alerted."
    return f"Yeh payment suraksha ke liye rok di gayi hai. {reason} Parivar ko alert bhej diya gaya hai."


def _handoff_text(payee: str, amount: int, mode: str, lang: str) -> str:
    if mode == "upi_handoff":
        if lang == "mr":
            return f"{payee} यांना {amount} रुपये भरण्यासाठी UPI अ‍ॅप उघडा. PIN फक्त अ‍ॅपमध्ये टाका."
        if lang == "en":
            return f"Tap Open UPI app to pay Rs {amount} to {payee}. Enter your PIN only inside the UPI app."
        return f"{payee} ko {amount} rupaye bhejne ke liye Open UPI app dabayein. PIN sirf UPI app mein daalein."
    if lang == "mr":
        return f"{payee} यांना {amount} रुपयांची सिम्युलेटेड पावती तयार आहे."
    if lang == "en":
        return f"Simulated receipt prepared for Rs {amount} to {payee}."
    return f"{payee} ko {amount} rupaye ki simulated receipt taiyaar hai."


def process_turn(req: TurnRequest, llm_parsed: dict[str, Any] | None = None) -> TurnResponse:
    """Process a single user turn through the authoritative backend state machine."""
    session = get_session(req.session_id)
    parsed = llm_parsed or parse_utterance(req.text)
    lang = _resolve_lang(parsed["language"], req.lang_hint)
    session.language = lang

    # Explicit stop commands cancel even while answering the phone-pressure
    # question. A plain "no" there still means "no caller is pressuring me".
    words = set(re.findall(r"[\w\u0900-\u097F]+", req.text.casefold()))
    if words & {"cancel", "stop", "ruko", "नको", "थांबा", "रद्द"} or re.search(
        r"\bmat\s+karo\b", req.text.casefold()
    ):
        return _cancel_response(session, lang, parsed["language"])

    # 1. Hard rule: never accept PIN or OTP digits by voice
    if parsed.get("pin_otp_detected"):
        session.state = "IDLE"
        _clear_payment(session)
        msg = (
            "हा नंबर कोणालाही सांगू नका."
            if lang == "mr"
            else "Never share your PIN or OTP with anyone."
            if lang == "en"
            else "Yeh number kisi ko mat batayiye."
        )
        return TurnResponse(
            intent="unknown",
            entities=EntitiesModel(),
            language=parsed["language"],
            risk=RiskModel(score=50, level="warn", reason_text=msg),
            reply=ReplyModel(text=msg, lang=lang, ask="none"),
            state="IDLE",
            payment=PaymentModel(status="blocked", mode="none"),
        )

    # Sync stateless context.pending_payment if provided and session has none
    if req.context and req.context.pending_payment and session.pending_payment is None:
        session.pending_payment = dict(req.context.pending_payment)
        if session.state == "IDLE":
            session.state = "WARN_SPEAK"
            session.ask = "phone_pressure_question"

    intent = parsed["intent"]
    entities_dict = parsed["entities"]

    # A new request (including an incomplete or unrecognized correction)
    # invalidates the previous question and receipt before any early return.
    if intent not in ("confirm", "deny"):
        _clear_payment(session)

    # 2. Low confidence handling (< 0.6) -> ask CLARIFY ("Did you say '...'?")
    if req.confidence < 0.6 and intent not in ("confirm", "deny"):
        session.state = "CLARIFY"
        session.ask = "clarify_confirm"
        session.pending_payment = {
            "payee": entities_dict.get("payee"),
            "payee_known": entities_dict.get("payee_known", False),
            "amount": entities_dict.get("amount"),
            "bill_type": entities_dict.get("bill_type"),
            "original_text": req.text,
        }
        guess = req.text.strip()
        reply_txt = (
            f"तुम्ही '{guess}' असे म्हणालात का? हो किंवा नाही बोला."
            if lang == "mr"
            else f"Did you say '{guess}'? Please say Yes or No."
            if lang == "en"
            else f"Kya aapne kaha '{guess}'? Haan ya na boliye."
        )
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=RiskModel(),
            reply=ReplyModel(text=reply_txt, lang=lang, ask="clarify_confirm"),
            state="CLARIFY",
            payment=PaymentModel(),
        )

    # 3. Handle follow-up responses (Yes / No) when awaiting confirmation or phone-pressure answer
    if (
        intent in ("confirm", "deny")
        and session.pending_payment is not None
        and (
            session.ask in {"clarify_confirm", "phone_pressure_question", "confirm", "second_confirm"}
            or (session.state == "HANDOFF" and session.completed_payment is not None)
        )
    ):
        pending = session.pending_payment

        # 3a. Clarify confirmation -> transition into risk check + READBACK / WARN / BLOCK (never skip readback)
        if session.ask == "clarify_confirm":
            if intent == "confirm":
                payee = pending.get("payee")
                payee_known = pending.get("payee_known", False)
                amount = pending.get("amount")
                bill_type = pending.get("bill_type")
                orig_text = pending.get("original_text", req.text)

                risk = evaluate_risk(
                    text=orig_text,
                    payee=payee,
                    payee_known=payee_known,
                    amount=amount,
                    lang=lang,
                )
                session.last_risk = risk

                if risk["level"] == "block":
                    alert = alert_store.create_alert(
                        attempted_text=orig_text,
                        payee=payee,
                        amount=amount,
                        risk_score=risk["score"],
                        signals=risk["signals"],
                        reason_text=risk["reason_text"],
                        language=lang,
                        session_id=req.session_id,
                    )
                    session.state = "BLOCK_SPEAK"
                    session.ask = "none"
                    session.pending_payment = None
                    return TurnResponse(
                        intent=intent,
                        entities=EntitiesModel(
                            payee=payee,
                            payee_known=payee_known,
                            amount=amount,
                            bill_type=bill_type,
                        ),
                        language=parsed["language"],
                        risk=RiskModel(**risk),
                        reply=ReplyModel(text=_block_text(risk["reason_text"], lang), lang=lang, ask="none"),
                        state="BLOCK_SPEAK",
                        payment=PaymentModel(status="blocked", mode="none"),
                        family_alert_id=alert["id"],
                    )

                if not payee or amount is None:
                    session.state = "CLARIFY"
                    session.ask = "clarify"
                    session.pending_payment = None
                    clarify_msg = (
                        "कृपया कोणास आणि किती रुपये पाठवायचे ते स्पष्ट सांगा."
                        if lang == "mr"
                        else "Please tell me clearly who to pay and the amount."
                        if lang == "en"
                        else "Kripya batayein kisko aur kitne rupaye bhejne hain."
                    )
                    return TurnResponse(
                        intent=intent,
                        entities=EntitiesModel(
                            payee=payee,
                            payee_known=payee_known,
                            amount=amount,
                            bill_type=bill_type,
                        ),
                        language=parsed["language"],
                        risk=RiskModel(**risk),
                        reply=ReplyModel(text=clarify_msg, lang=lang, ask="clarify"),
                        state="CLARIFY",
                        payment=PaymentModel(),
                    )

                if risk["level"] == "warn":
                    session.state = "WARN_SPEAK"
                    session.ask = "phone_pressure_question"
                    return TurnResponse(
                        intent=intent,
                        entities=EntitiesModel(
                            payee=payee,
                            payee_known=payee_known,
                            amount=amount,
                            bill_type=bill_type,
                        ),
                        language=parsed["language"],
                        risk=RiskModel(**risk),
                        reply=ReplyModel(
                            text=_phone_pressure_question(risk["reason_text"], lang),
                            lang=lang,
                            ask="phone_pressure_question",
                        ),
                        state="WARN_SPEAK",
                        payment=PaymentModel(),
                    )

                session.state = "READBACK"
                session.ask = "confirm"
                return TurnResponse(
                    intent=intent,
                    entities=EntitiesModel(
                        payee=payee,
                        payee_known=payee_known,
                        amount=amount,
                        bill_type=bill_type,
                    ),
                    language=parsed["language"],
                    risk=RiskModel(**risk),
                    reply=ReplyModel(
                        text=_readback_text(payee, amount, lang, bill_type),
                        lang=lang,
                        ask="confirm",
                    ),
                    state="READBACK",
                    payment=PaymentModel(),
                )
            # If user denied the low-confidence guess, fall through to CANCEL below

        # 3b. Phone-pressure follow-up on WARN
        if session.ask == "phone_pressure_question":
            if intent == "confirm":
                risk = evaluate_risk(
                    text=pending.get("original_text", "") + " " + req.text,
                    payee=pending.get("payee"),
                    payee_known=pending.get("payee_known", False),
                    amount=pending.get("amount"),
                    lang=lang,
                    third_party_pressure=True,
                )
                alert = alert_store.create_alert(
                    attempted_text=pending.get("original_text", req.text),
                    payee=pending.get("payee"),
                    amount=pending.get("amount"),
                    risk_score=risk["score"],
                    signals=risk["signals"],
                    reason_text=risk["reason_text"],
                    language=lang,
                    session_id=req.session_id,
                )
                session.state = "BLOCK_SPEAK"
                session.ask = "none"
                session.pending_payment = None
                return TurnResponse(
                    intent=intent,
                    entities=EntitiesModel(
                        payee=pending.get("payee"),
                        payee_known=pending.get("payee_known", False),
                        amount=pending.get("amount"),
                        bill_type=pending.get("bill_type"),
                    ),
                    language=parsed["language"],
                    risk=RiskModel(**risk),
                    reply=ReplyModel(text=_block_text(risk["reason_text"], lang), lang=lang, ask="none"),
                    state="BLOCK_SPEAK",
                    payment=PaymentModel(status="blocked", mode="none"),
                    family_alert_id=alert["id"],
                )
            else:
                session.state = "SECOND_CONFIRM"
                session.ask = "second_confirm"
                payee = pending.get("payee") or "Unknown"
                amount = pending.get("amount") or 0
                return TurnResponse(
                    intent=intent,
                    entities=EntitiesModel(
                        payee=pending.get("payee"),
                        payee_known=pending.get("payee_known", False),
                        amount=pending.get("amount"),
                        bill_type=pending.get("bill_type"),
                    ),
                    language=parsed["language"],
                    risk=RiskModel(**(session.last_risk or {})),
                    reply=ReplyModel(
                        text=_second_confirm_text(payee, amount, lang),
                        lang=lang,
                        ask="second_confirm",
                    ),
                    state="SECOND_CONFIRM",
                    payment=PaymentModel(),
                )

        # 3c. Standard confirmation or second confirmation
        if intent == "confirm":
            risk = evaluate_risk(
                text=pending.get("original_text", req.text),
                payee=pending.get("payee"),
                payee_known=pending.get("payee_known", False),
                amount=pending.get("amount"),
                lang=lang,
                third_party_pressure=False,
            )
            session.last_risk = risk

            if risk["level"] == "block":
                alert = alert_store.create_alert(
                    attempted_text=pending.get("original_text", req.text),
                    payee=pending.get("payee"),
                    amount=pending.get("amount"),
                    risk_score=risk["score"],
                    signals=risk["signals"],
                    reason_text=risk["reason_text"],
                    language=lang,
                    session_id=req.session_id,
                )
                session.state = "BLOCK_SPEAK"
                session.ask = "none"
                session.pending_payment = None
                return TurnResponse(
                    intent=intent,
                    entities=EntitiesModel(
                        payee=pending.get("payee"),
                        payee_known=pending.get("payee_known", False),
                        amount=pending.get("amount"),
                        bill_type=pending.get("bill_type"),
                    ),
                    language=parsed["language"],
                    risk=RiskModel(**risk),
                    reply=ReplyModel(text=_block_text(risk["reason_text"], lang), lang=lang, ask="none"),
                    state="BLOCK_SPEAK",
                    payment=PaymentModel(status="blocked", mode="none"),
                    family_alert_id=alert["id"],
                )

            if session.completed_payment is not None:
                pay_info = session.completed_payment
                return TurnResponse(
                    intent=intent,
                    entities=EntitiesModel(
                        payee=pending.get("payee"),
                        payee_known=pending.get("payee_known", False),
                        amount=pending.get("amount"),
                        bill_type=pending.get("bill_type"),
                    ),
                    language=parsed["language"],
                    risk=RiskModel(**risk),
                    reply=ReplyModel(
                        text=_handoff_text(pending.get("payee") or "Payee", pending.get("amount") or 0, pay_info["mode"], lang),
                        lang=lang,
                        ask="none",
                    ),
                    state="HANDOFF",
                    payment=PaymentModel(**pay_info),
                )

            payee = pending.get("payee") or "Payee"
            amount = pending.get("amount") or 0
            bill_type = pending.get("bill_type")
            pay_info = prepare_payment(payee, amount, bill_type)
            session.completed_payment = pay_info
            session.state = "HANDOFF"
            session.ask = "none"
            session.pending_payment = pending
            return TurnResponse(
                intent=intent,
                entities=EntitiesModel(
                    payee=payee,
                    payee_known=pending.get("payee_known", False),
                    amount=amount,
                    bill_type=bill_type,
                ),
                language=parsed["language"],
                risk=RiskModel(**risk),
                reply=ReplyModel(
                    text=_handoff_text(payee, amount, pay_info["mode"], lang),
                    lang=lang,
                    ask="none",
                ),
                state="HANDOFF",
                payment=PaymentModel(**pay_info),
            )

        # User denied / cancelled
        return _cancel_response(session, lang, parsed["language"])

    # 4. Balance check
    if intent == "check_balance":
        session.state = "IDLE"
        session.ask = "none"
        bal_msg = (
            f"तुमच्या खात्यात {BALANCE_INR:,} रुपये शिल्लक आहेत."
            if lang == "mr"
            else f"Your account balance is Rs {BALANCE_INR:,}."
            if lang == "en"
            else f"Aapke khaate mein {BALANCE_INR:,} rupaye balance hai."
        )
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(),
            language=parsed["language"],
            risk=RiskModel(),
            reply=ReplyModel(text=bal_msg, lang=lang, ask="none"),
            state="IDLE",
            payment=PaymentModel(),
        )

    # 5. Bill inquiry
    if intent == "bill_inquiry":
        btype = entities_dict.get("bill_type") or "electricity"
        bill = BILLS.get(btype, BILLS["electricity"])
        session.state = "IDLE"
        session.ask = "none"
        inq_msg = (
            f"{bill['biller']} बिल {bill['amount']} रुपये आहे, {bill['due_in_days']} दिवसांत भरायचे आहे."
            if lang == "mr"
            else f"Your {bill['biller']} bill is Rs {bill['amount']}, due in {bill['due_in_days']} days."
            if lang == "en"
            else f"Aapka {bill['biller']} bill {bill['amount']} rupaye hai, {bill['due_in_days']} din mein due hai."
        )
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=RiskModel(),
            reply=ReplyModel(text=inq_msg, lang=lang, ask="none"),
            state="IDLE",
            payment=PaymentModel(),
        )

    # 6. Payment request (pay_bill / pay_person)
    if intent in ("pay_bill", "pay_person"):
        session.completed_payment = None
        payee = entities_dict.get("payee")
        payee_known = entities_dict.get("payee_known", False)
        amount = entities_dict.get("amount")
        bill_type = entities_dict.get("bill_type")

        if bill_type and bill_type in BILLS and amount is None:
            amount = BILLS[bill_type]["amount"]
            entities_dict["amount"] = amount

        risk = evaluate_risk(
            text=req.text,
            payee=payee,
            payee_known=payee_known,
            amount=amount,
            lang=lang,
        )
        session.last_risk = risk

        if risk["level"] == "block":
            alert = alert_store.create_alert(
                attempted_text=req.text,
                payee=payee,
                amount=amount,
                risk_score=risk["score"],
                signals=risk["signals"],
                reason_text=risk["reason_text"],
                language=lang,
                session_id=req.session_id,
            )
            session.state = "BLOCK_SPEAK"
            session.ask = "none"
            session.pending_payment = None
            return TurnResponse(
                intent=intent,
                entities=EntitiesModel(**entities_dict),
                language=parsed["language"],
                risk=RiskModel(**risk),
                reply=ReplyModel(text=_block_text(risk["reason_text"], lang), lang=lang, ask="none"),
                state="BLOCK_SPEAK",
                payment=PaymentModel(status="blocked", mode="none"),
                family_alert_id=alert["id"],
            )

        if not payee or amount is None:
            session.state = "CLARIFY"
            session.ask = "clarify"
            clarify_msg = (
                "कृपया कोणास आणि किती रुपये पाठवायचे ते स्पष्ट सांगा."
                if lang == "mr"
                else "Please tell me clearly who to pay and the amount."
                if lang == "en"
                else "Kripya batayein kisko aur kitne rupaye bhejne hain."
            )
            return TurnResponse(
                intent=intent,
                entities=EntitiesModel(**entities_dict),
                language=parsed["language"],
                risk=RiskModel(**risk),
                reply=ReplyModel(text=clarify_msg, lang=lang, ask="clarify"),
                state="CLARIFY",
                payment=PaymentModel(),
            )

        session.pending_payment = {
            "payee": payee,
            "payee_known": payee_known,
            "amount": amount,
            "bill_type": bill_type,
            "original_text": req.text,
        }

        if risk["level"] == "warn":
            session.state = "WARN_SPEAK"
            session.ask = "phone_pressure_question"
            return TurnResponse(
                intent=intent,
                entities=EntitiesModel(**entities_dict),
                language=parsed["language"],
                risk=RiskModel(**risk),
                reply=ReplyModel(
                    text=_phone_pressure_question(risk["reason_text"], lang),
                    lang=lang,
                    ask="phone_pressure_question",
                ),
                state="WARN_SPEAK",
                payment=PaymentModel(),
            )

        # ALLOW -> READBACK
        session.state = "READBACK"
        session.ask = "confirm"
        return TurnResponse(
            intent=intent,
            entities=EntitiesModel(**entities_dict),
            language=parsed["language"],
            risk=RiskModel(**risk),
            reply=ReplyModel(
                text=_readback_text(payee, amount, lang, bill_type),
                lang=lang,
                ask="confirm",
            ),
            state="READBACK",
            payment=PaymentModel(),
        )

    # 7. Unknown fallback
    session.state = "IDLE"
    session.ask = "none"
    unknown_msg = (
        "मला समजले नाही. कृपया बिल भरायचे किंवा पैसे पाठवायचे ते सांगा."
        if lang == "mr"
        else "I didn't understand that. Please say who you want to pay or which bill to pay."
        if lang == "en"
        else "Mujhe samajh nahi aaya. Kripya batayein kaunsa bill ya kisko payment karni hai."
    )
    return TurnResponse(
        intent="unknown",
        entities=EntitiesModel(**entities_dict),
        language=parsed["language"],
        risk=RiskModel(),
        reply=ReplyModel(text=unknown_msg, lang=lang, ask="none"),
        state="IDLE",
        payment=PaymentModel(),
    )
