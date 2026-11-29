"""Generate the text-based Round 2 Bolo Pay pitch deck PDF."""

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUTPUT = "BoloPay_Pitch_Deck.pdf"
NAVY = colors.HexColor("#172554")
BLUE = colors.HexColor("#1D4ED8")
PALE = colors.HexColor("#EFF6FF")
INK = colors.HexColor("#172033")
MUTED = colors.HexColor("#475569")
ORANGE = colors.HexColor("#F97316")

base = getSampleStyleSheet()
title = ParagraphStyle(
    "DeckTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=34,
    leading=40, alignment=TA_CENTER, textColor=colors.white, spaceAfter=14,
)
subtitle = ParagraphStyle(
    "DeckSubtitle", parent=base["Normal"], fontSize=17, leading=24,
    alignment=TA_CENTER, textColor=colors.white,
)
heading = ParagraphStyle(
    "SlideHeading", parent=base["Heading1"], fontName="Helvetica-Bold",
    fontSize=25, leading=30, textColor=NAVY, spaceAfter=14,
)
body = ParagraphStyle(
    "DeckBody", parent=base["BodyText"], fontSize=15, leading=21,
    textColor=INK, spaceAfter=10,
)
small = ParagraphStyle(
    "DeckSmall", parent=body, fontSize=10, leading=14, textColor=MUTED,
)
cell = ParagraphStyle("DeckCell", parent=body, fontSize=11, leading=15, spaceAfter=2)
cell_head = ParagraphStyle(
    "DeckCellHead", parent=cell, fontName="Helvetica-Bold", textColor=colors.white,
)
callout = ParagraphStyle(
    "DeckCallout", parent=body, fontSize=17, leading=24, textColor=NAVY,
    backColor=PALE, borderColor=BLUE, borderWidth=1, borderPadding=12,
)


def p(text: str, style=body) -> Paragraph:
    return Paragraph(text, style)


def bullet(text: str) -> Paragraph:
    return p(f"<font color='{ORANGE.hexval()}'>●</font>&nbsp;&nbsp;{text}")


def table(rows, widths, header=True):
    rendered = [
        [p(str(value), cell_head if header and row_index == 0 else cell) for value in row]
        for row_index, row in enumerate(rows)
    ]
    t = Table(rendered, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, PALE]),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    t.setStyle(TableStyle(style))
    return t


def footer(canvas, doc):
    canvas.saveState()
    w, _ = landscape(letter)
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.line(0.55 * inch, 0.42 * inch, w - 0.55 * inch, 0.42 * inch)
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(MUTED)
    canvas.drawString(0.58 * inch, 0.24 * inch, "Bolo Pay | Build for Bharat Round 2 | Prototype")
    canvas.drawRightString(w - 0.58 * inch, 0.24 * inch, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(
    OUTPUT,
    pagesize=landscape(letter),
    leftMargin=0.65 * inch,
    rightMargin=0.65 * inch,
    topMargin=0.55 * inch,
    bottomMargin=0.65 * inch,
    title="Bolo Pay - Round 2 Pitch Deck",
    author="Team T-SKY",
    subject="Voice-first payment safety prototype for elders",
)

slides = []

# 1. Title
slides += [Spacer(1, 0.5 * inch)]
cover = Table(
    [[[
        p("BOLO PAY", title),
        p("A voice-first payment-safety prototype for older adults in India", subtitle),
        Spacer(1, 0.18 * inch),
        p("Speak in Hindi, Marathi, or English. Review the details. Confirm before a payment handoff.", subtitle),
        Spacer(1, 0.18 * inch),
        p("No spoken PINs. No real bill settlement in this prototype.", subtitle),
    ]]],
    colWidths=[9.45 * inch],
    rowHeights=[4.7 * inch],
)
cover.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), NAVY),
    ("BOX", (0, 0), (-1, -1), 0, NAVY),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("LEFTPADDING", (0, 0), (-1, -1), 28),
    ("RIGHTPADDING", (0, 0), (-1, -1), 28),
    ("TOPPADDING", (0, 0), (-1, -1), 20),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 20),
]))
slides += [cover, Spacer(1, 0.2 * inch), p("Team T-SKY · Round 2 · November 2026", small), PageBreak()]

# 2. Problem
slides += [p("The problem", heading)]
slides += [p(
    "Paying a familiar household bill can still be difficult when an elder must navigate small controls, "
    "text-heavy screens, unfamiliar payment details, or pressure from a caller. A wrong transfer can be hard to reverse.")]
slides += [Spacer(1, 0.08 * inch), p(
    "India had an estimated <b>153 million people aged 60 and above in 2022</b>. This is the broad demographic "
    "context for the problem, not a claim that all older adults need or would use this product. UNFPA projects "
    "the 60+ population to reach about 347 million by 2050.<br/>"
    "Source: UNFPA India, <link href='https://india.unfpa.org/en/news/indias-ageing-population-why-it-matters-more-ever' color='#1D4ED8'>India's ageing population (23 Dec 2023)</link>.", callout)]
slides += [Spacer(1, 0.1 * inch), p(
    "The prototype focuses on a narrow moment: an elder asks to pay a bill, sees and hears a readback, "
    "and gets a chance to stop before payment.") , PageBreak()]

# 3. Solution
slides += [p("The solution: a careful voice flow", heading)]
slides += [table([
    ["Step", "What the prototype does"],
    ["1 · Ask", "The user speaks or selects a built-in demo phrase in Hindi, Marathi, or English."],
    ["2 · Read back", "Bolo Pay identifies the request and reads back the recipient and amount before asking for confirmation."],
    ["3 · Check", "Deterministic rules score scam signals. Risky requests are warned about or blocked; blocked requests appear on the family screen."],
    ["4 · Confirm", "Confirmation is tied to the current request. Yes/No controls remain available."],
    ["5 · Handoff", "This build creates a simulated receipt by default. Any configured UPI link is only a handoff; the UPI app authorizes payment."],
], [1.55 * inch, 7.9 * inch])]
slides += [Spacer(1, 0.18 * inch), p(
    "<b>Scope:</b> Bill data is mock data. This prototype does not fetch a real utility bill or verify settlement. "
    "It never asks the user to speak a PIN or OTP.", callout), PageBreak()]

# 4. Users and reach
slides += [p("Who it is for and how we would start", heading)]
slides += [table([
    ["User", "Need"],
    ["Older adult managing household payments", "A large, voice-led way to state a familiar request and check the details."],
    ["Adult child or family helper", "A simple way to help set up known bill context and review a blocked request."],
], [3.0 * inch, 6.45 * inch])]
slides += [Spacer(1, 0.18 * inch), p(
    "<b>Reach:</b> UNFPA estimated 153 million Indians were 60+ in 2022 and projects about 347 million by 2050. "
    "These figures describe the demographic, not a serviceable market forecast. The initial pilot hypothesis is "
    "families in Pune housing societies, starting with electricity-bill requests and Marathi/Hindi support.")]
slides += [p(
    "<b>First pilot:</b> Partner with two housing societies and invite adult children and elders to try the same "
    "legitimate-bill and scam-pressure tasks. Record completion, misrecognitions, false alarms, and where users need help. "
    "No user-study results are claimed yet.", callout), PageBreak()]

# 5. Dependencies and fallback
slides += [p("Dependencies and fallbacks", heading)]
slides += [table([
    ["Dependency", "Prototype use", "If it is unavailable or costly"],
    ["Browser speech", "Keyless voice input/output where the browser supports it.", "Use demo phrases and on-screen Yes/No controls; support varies by browser/device."],
    ["Sarvam AI", "Optional speech-to-text and text-to-speech API.", "Leave the key unset; use browser speech or demo phrases."],
    ["Gemini / OpenAI API", "Optional structured language extraction.", "Leave the key unset; the deterministic parser and risk rules remain active."],
    ["UPI app", "Optional payment-app handoff after confirmation.", "Default is a simulated receipt; no payment is represented as settled."],
    ["Docker", "Builds and serves the complete web app and API on port 8080.", "Self-host the same Compose setup; no provider key is required to start."],
], [1.65 * inch, 3.1 * inch, 4.7 * inch])]
slides += [Spacer(1, 0.14 * inch), p(
    "Optional API use can incur provider charges. Keys stay on the server; the submitted frontend bundle contains no provider credentials.", small), PageBreak()]

# 6. Evidence and limits
slides += [p("What is built — and what is not", heading)]
slides += [table([
    ["Built in the prototype", "Still to validate or build"],
    ["React/FastAPI app; keyless demo flows; Hindi/Marathi/English parsing; deterministic risk rules; confirmation and cancellation; family alerts; Docker Compose.", "Real utility bill retrieval and settlement; authenticated family accounts; durable multi-household storage; production security and accessibility review."],
    ["Automated checks: 40 fixed language/risk cases; 24/24 labelled risky cases flagged; 0/16 legitimate cases incorrectly blocked in that small dataset.", "These scripted results are not real-world accuracy or user-study results. Voice recognition varies by device, accent, and noise."],
    ["Simulated payment is clearly labelled. A configured UPI link would only open the user's payment app.", "Actual-phone microphone behavior and UPI handoff need a supervised device test before any live payment claim."],
], [4.75 * inch, 4.7 * inch])]
slides += [Spacer(1, 0.16 * inch), p(
    "The small test set is useful for regressions, not proof of scam-detection performance in the wild.", callout), PageBreak()]

# 7. Close / how to run
slides += [p("A small, testable first step", heading)]
slides += [bullet("Start with adult-child referrals through housing societies and senior community groups in Pune.")]
slides += [bullet("Run supervised trials with two tasks: pay a known bill; respond to an urgent unknown-recipient request.")]
slides += [bullet("Improve speech capture, language clarity, and false-alarm handling from observed results before expanding.")]
slides += [Spacer(1, 0.2 * inch), p(
    "<b>Run the prototype:</b> from the source checkout, run <font name='Courier'>docker compose up --build</font>. "
    "Open <font name='Courier'>http://localhost:8080</font>. No API keys are required for the demo flow.")]
slides += [Spacer(1, 0.2 * inch), p(
    "github.com/yuval728/BolPay<br/><br/><b>Bolo Pay</b><br/>A voice-led readback and pause before payment.", callout)]

doc.build(slides, onFirstPage=footer, onLaterPages=footer)
print(f"Pitch deck generated: {OUTPUT}")
