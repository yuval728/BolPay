"""Multilingual prompt text helpers for dialog turns."""

from __future__ import annotations

from app.mock import BILLS


def readback_text(payee: str, amount: int, lang: str, bill_type: str | None = None) -> str:
    """Readback confirmation text asking the elder to confirm payee and amount."""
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


def phone_pressure_question(reason: str, lang: str) -> str:
    """Ask whether someone on the phone is pressuring the elder to pay."""
    if lang == "mr":
        return f"{reason} कोणी फोनवर तुम्हाला पैसे पाठवायला सांगत आहे का?"
    if lang == "en":
        return f"{reason} Is someone on the phone telling you to make this payment?"
    return f"{reason} Kya koi phone par aapko payment karne ko bol raha hai?"


def second_confirm_text(payee: str, amount: int, lang: str) -> str:
    """Second confirmation text after the elder denies phone pressure."""
    if lang == "mr":
        return f"खात्री करा: {payee} यांना {amount} रुपये पाठवायचे का? हो किंवा नाही बोला."
    if lang == "en":
        return f"Please confirm again: send Rs {amount} to {payee}? Say Yes or No."
    return f"Dobara confirm karein: {payee} ko {amount} rupaye bhejne hain? Haan ya na boliye."


def block_text(reason: str, lang: str) -> str:
    """Block message explaining why the payment was stopped."""
    if lang == "mr":
        return f"ही पेमेंट थांबवली आहे. {reason} कुटुंबाला सूचना पाठवली आहे."
    if lang == "en":
        return f"This payment is blocked for your safety. {reason} Your family has been alerted."
    return f"Yeh payment suraksha ke liye rok di gayi hai. {reason} Parivar ko alert bhej diya gaya hai."


def handoff_text(payee: str, amount: int, mode: str, lang: str) -> str:
    """Handoff text when the payment is ready for UPI or simulated receipt."""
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


def clarify_confirm_guess(guess: str, lang: str) -> str:
    """Low-confidence clarification prompt echoing what the system heard."""
    if lang == "mr":
        return f"तुम्ही '{guess}' असे म्हणालात का? हो किंवा नाही बोला."
    if lang == "en":
        return f"Did you say '{guess}'? Please say Yes or No."
    return f"Kya aapne kaha '{guess}'? Haan ya na boliye."


def clarify_missing(lang: str) -> str:
    """Ask the elder to specify payee and amount clearly."""
    if lang == "mr":
        return "कृपया कोणास आणि किती रुपये पाठवायचे ते स्पष्ट सांगा."
    if lang == "en":
        return "Please tell me clearly who to pay and the amount."
    return "Kripya batayein kisko aur kitne rupaye bhejne hain."


def pin_otp_warning(lang: str) -> str:
    """Warn the elder never to share PIN or OTP by voice."""
    if lang == "mr":
        return "हा नंबर कोणालाही सांगू नका."
    if lang == "en":
        return "Never share your PIN or OTP with anyone."
    return "Yeh number kisi ko mat batayiye."


def balance_message(amount: int, lang: str) -> str:
    """Return the account balance in the chosen language."""
    if lang == "mr":
        return f"तुमच्या खात्यात {amount:,} रुपये शिल्लक आहेत."
    if lang == "en":
        return f"Your account balance is Rs {amount:,}."
    return f"Aapke khaate mein {amount:,} rupaye balance hai."


def bill_inquiry_message(biller: str, amount: int, due_in_days: int, lang: str) -> str:
    """Return bill inquiry details in the chosen language."""
    if lang == "mr":
        return f"{biller} बिल {amount} रुपये आहे, {due_in_days} दिवसांत भरायचे आहे."
    if lang == "en":
        return f"Your {biller} bill is Rs {amount}, due in {due_in_days} days."
    return f"Aapka {biller} bill {amount} rupaye hai, {due_in_days} din mein due hai."


def unknown_message(lang: str) -> str:
    """Fallback when the utterance is not understood."""
    if lang == "mr":
        return "मला समजले नाही. कृपया बिल भरायचे किंवा पैसे पाठवायचे ते सांगा."
    if lang == "en":
        return "I didn't understand that. Please say who you want to pay or which bill to pay."
    return "Mujhe samajh nahi aaya. Kripya batayein kaunsa bill ya kisko payment karni hai."
