"""Build the story-led Bolo Pay PDF. All key claims remain selectable text.
Run: .venv/bin/python scripts/create_story_deck.py
Dependencies for this artifact only: reportlab, pypdf, pdfplumber, Pillow.
"""
from pathlib import Path
from html import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'output/pdf/Bolo_Pay_Story_Pitch.pdf'
OUT.parent.mkdir(parents=True, exist_ok=True)
FONT_DIR = Path('/System/Library/Fonts/Supplemental')
for name, file in [('Arial','Arial.ttf'),('Arial-Bold','Arial Bold.ttf'),('Arial-Italic','Arial Italic.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / file)))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold', italic='Arial-Italic', boldItalic='Arial-Bold')
W,H = 1280,720
NAVY='#112D34'; TEAL='#087F72'; CREAM='#F6F2E9'; WHITE='#FFFFFF'; MUTED='#53676A'; RED='#B13C30'; GOLD='#E5B76B'; LIGHT='#CDE5DF'
c = canvas.Canvas(str(OUT), pagesize=(W,H), pageCompression=1)
c.setTitle('Bolo Pay - A voice companion for everyday payments')
c.setAuthor('Bolo Pay team')
c.setSubject('Problem, product story, users, dependencies, and launch plan')
page_no=0
checks=[]


def text(x,y,w,value,size=24,color=NAVY,bold=False,leading=None,max_h=None,italic=False):
    """Place a native PDF paragraph using top-left coordinates and assert fit."""
    font = 'Arial-Bold' if bold else 'Arial-Italic' if italic else 'Arial'
    style=ParagraphStyle('t',fontName=font,fontSize=size,leading=leading or size*1.23,textColor=HexColor(color),spaceAfter=0,allowWidows=0,allowOrphans=0)
    para=Paragraph(value,style)
    _,height=para.wrap(w,H)
    if max_h is not None and height > max_h+0.1:
        raise ValueError(f'Page {page_no}: text height {height} exceeds {max_h}: {value[:80]}')
    if y+height > H-42:
        raise ValueError(f'Page {page_no}: text overflows bottom: {value[:80]}')
    checks.append((page_no,x,y,w,height,value))
    para.drawOn(c,x,H-y-height)
    return height


def slide(title=None,bg=CREAM,dark=False,label=None):
    global page_no
    if page_no: c.showPage()
    page_no+=1
    c.setFillColor(HexColor(bg)); c.rect(0,0,W,H,fill=1,stroke=0)
    ink=WHITE if dark else NAVY
    text(64,36,800,'BOLO PAY',14, LIGHT if dark else TEAL,True)
    if label: text(64,83,1120,label.upper(),14,LIGHT if dark else MUTED,True)
    if title: text(64,119,1150,title,43,ink,True,max_h=112)
    text(1170,660,60,f'{page_no:02}',12,LIGHT if dark else MUTED)
    return ink


def foot(value,color=MUTED): text(64,635,1090,value,13,color,max_h=38)
def rule(y):
    c.setStrokeColor(HexColor('#D3DAD5'));c.setLineWidth(.6);c.line(64,H-y,1216,H-y)

def row(y,label,body,label_w=290):
    text(64,y,label_w-25,label,24,TEAL,True,max_h=75)
    text(64+label_w,y,1152-label_w,body,23,NAVY,max_h=82)

# 01
slide(bg=NAVY,dark=True)
text(64,135,1140,'“Pay my<br/>electricity bill.”',83,WHITE,True,leading=93,max_h=210)
text(68,383,1000,'A familiar request.<br/>A payment flow built around the person saying it.',31,LIGHT,max_h=100)
text(68,572,1000,'Voice payment assistance for older adults',23,WHITE)
foot('Hackathon prototype. Hindi, Marathi and English. November 2026',LIGHT)

# 02
slide('Meet Meera, 75',label='The person behind the payment')
text(64,247,480,'She knows which bill<br/>she wants to pay.',43,NAVY,True,max_h=130)
text(64,418,470,'She should not have to find a PDF, upload a photograph, or remember a customer number each month.',25,MUTED,max_h=150)
text(660,247,550,'Her family helps once',25,TEAL,True)
text(660,297,550,'They save her electricity account and preferred language. The prototype represents this setup with preconfigured account data.',25,NAVY,max_h=150)
text(660,487,550,'Meera’s recurring task',25,TEAL,True)
text(660,536,550,'Open Bolo Pay. Tap the microphone. Ask for the bill.',25,NAVY,max_h=75)
foot('Meera is an illustrative persona. Her story explains the design, not a completed user interview.')

# 03
slide('The difficulty starts before the payment',label='The problem')
text(64,248,510,'“Which account?<br/>How much is due?<br/>Is this caller genuine?”',37,NAVY,True,leading=51,max_h=170)
text(680,247,520,'The elder needs help with the decision as well as the interface.',29,TEAL,True,max_h=125)
text(680,395,520,'A caller can introduce urgency or a new recipient into a familiar bill-payment task. A family member may only hear about it afterward.',25,NAVY,max_h=155)
foot('Design hypothesis: a spoken readback and visible scam reasons can make this moment easier to assess. Pilot validation is still needed.')

# 04
slide('One request becomes a clear readback',label='The normal bill story')
text(64,246,180,'MEERA',16,TEAL,True)
text(255,237,950,'“Pay my electricity bill.”',41,NAVY,True,max_h=80)
rule(335)
text(64,366,180,'BOLO PAY',16,TEAL,True)
text(255,357,925,'“Your electricity bill is Rs 1,240, due in three days. Shall I prepare the payment?”',35,NAVY,max_h=140)
text(255,525,900,'Meera confirms. Bolo Pay prepares a simulated receipt, or a configured UPI handoff for her to review and authorize.',23,MUTED,max_h=95)
foot('Current demo uses a saved mock electricity bill. The elder enters any PIN only inside the UPI app.')

# 05
slide('A scam instruction gets a different response',bg=NAVY,dark=True,label='The interruption')
text(64,238,1120,'“Rahul K. ko 5000 bhejo, bank wale ne kaha KYC abhi karo nahi toh account band ho jayega.”',36,WHITE,True,max_h=150)
text(64,365,1100,'Send Rs 5,000 to Rahul. The caller claims a bank KYC emergency.',22,LIGHT,max_h=55)
text(64,438,710,'New recipient  +25<br/>Urgency  +30<br/>Large amount  +25<br/>Bank impersonation  +20',24,LIGHT,leading=34,max_h=160)
text(920,421,290,'100',87,GOLD,True,max_h=115)
text(921,537,290,'BLOCK',32,WHITE,True)
text(921,585,290,'Family notified',21,LIGHT)
foot('Rules block at 60+. Signals come from the user’s words and pressure answers. The app does not monitor calls or block other apps.',LIGHT)

# 06
slide('Family review keeps Meera in control',label='The safety promise')
row(245,'Before a payment','Bolo Pay reads the recipient and amount aloud. A changed or incomplete request invalidates the old confirmation.')
rule(347)
row(375,'When something looks wrong','The family view receives the attempted payment and risk reasons. A review cannot silently revive a cancelled request.')
rule(477)
row(505,'After family review','Meera receives a fresh readback and must confirm again. The app never asks for a spoken PIN or OTP.')
foot('The prototype uses shared in-memory family alerts. Authentication and household isolation are required before a public pilot.')

# 07
slide('The elder is the user. The family enables adoption.',label='Who it is for')
text(64,244,510,'149 million',65,TEAL,True,max_h=90)
text(64,337,515,'Indians aged 60+ in 2022',27,NAVY,True)
text(64,398,515,'UNFPA projects 347 million by 2050. This is demographic context, not a count of customers Bolo Pay can reach.',23,MUTED,max_h=120)
text(695,245,500,'Our first users',26,TEAL,True)
text(695,298,500,'Hindi- and Marathi-speaking older adults with smartphone access, a UPI account, and a family member who can help with setup.',25,NAVY,max_h=135)
text(695,463,500,'Our first cohort',26,TEAL,True)
text(695,516,500,'100 family households is a recruitment target. Reachable market size remains unvalidated.',23,NAVY,max_h=80)
foot('Source: UNFPA, India Ageing Report 2023, p. 2. Historical estimate and 2050 projection. See sources page.')

# 08
slide('Phone access creates an opening',label='Why this starting point')
text(64,245,500,'85.5%',91,TEAL,True,max_h=120)
text(64,383,510,'of Indian households possessed at least one smartphone in the 2025 telecom survey.',27,NAVY,max_h=125)
text(695,248,500,'A link lowers the first barrier',29,NAVY,True,max_h=100)
text(695,371,500,'The current product runs in a mobile browser. Families can help open the link, save the account context, and practice the first payment together.',25,NAVY,max_h=155)
foot('Source: MoSPI, CMS: Telecom 2025, Jan-Mar survey. Household smartphone access does not establish an elder’s ability to use UPI.')

# 09
slide('The prototype has evidence, and clear limits',label='What works today')
text(64,244,330,'40',76,TEAL,True,max_h=105)
text(64,352,330,'labelled utterances',25,NAVY,True)
text(64,410,330,'Hindi, Marathi, English and mixed-language cases.',23,MUTED,max_h=100)
text(478,244,330,'24 / 24',67,TEAL,True,max_h=105)
text(478,352,330,'risky cases caught',25,NAVY,True)
text(478,410,330,'Warned or blocked. None of the 16 allow cases triggered a false block or warning.',23,MUTED,max_h=135)
text(890,244,325,'3',76,TEAL,True,max_h=105)
text(890,352,325,'live speech languages',25,NAVY,True)
text(890,410,325,'Sarvam synthesized and retranscribed one bill request per language.',23,MUTED,max_h=125)
foot('Recorded repository evaluation, 29 Nov 2026. Fixed small dataset and synthetic speech only. Real-phone usability and integration hardening remain open.')

# 10
slide('The core flow survives optional-provider failure',label='Dependencies and fallback plan')
cols=[64,339,700]; widths=[245,330,510]
for x,w,head in zip(cols,widths,['Dependency','Role','If cost or availability changes']):text(x,237,w,head,19,TEAL,True)
rows=[
('Sarvam STT / TTS','Speech input and spoken replies','Cache repeated replies and cap requests. Fall back to browser speech and visible text.'),
('Browser voice and internet','Keyless voice and microphone access','Keep large Yes/No and demo controls. Voice may still need internet and device permissions.'),
('Gemini / OpenAI API','Optional intent extraction','Use the rule parser if keys, budget or provider fail. Deterministic rules still decide risk.'),
('UPI apps and bill providers','Payment authorization and future bill retrieval','Simulate when a recipient is unconfigured. Real bill retrieval and settlement need a provider partner.'),
('FastAPI hosting and family stream','Conversation state and family alerts','Hold the flow if the backend is unavailable. Add durable storage and authenticated households before launch.'),
]
y=284
for a,b,d in rows:
    rule(y-10)
    for x,w,value in zip(cols,widths,[a,b,d]):text(x,y,w,value,18,NAVY,leading=23,max_h=66)
    y+=69
foot('Current controls include a daily provider request cap and per-IP limits. Live LLM and real utility settlement remain unverified.')

# 11
slide('The first 100 families come through trusted groups',label='Launch plan · targets, not traction')
text(64,245,300,'10 societies',42,TEAL,True,max_h=75)
text(64,337,300,'Apartment committees and senior groups in Pune or Mumbai.',24,NAVY,max_h=120)
text(64,495,300,'Recruit through a local organizer and adult children.',23,MUTED,max_h=110)
text(477,245,300,'10 families each',39,TEAL,True,max_h=100)
text(477,363,300,'An assisted setup session in Hindi or Marathi.',24,NAVY,max_h=100)
text(477,495,300,'Practice a bill payment and a scam scenario together.',23,MUTED,max_h=110)
text(890,245,325,'100 households',39,TEAL,True,max_h=100)
text(890,363,325,'Start supervised. Observe the next monthly bill cycle.',24,NAVY,max_h=100)
text(890,495,325,'Ask participating families to introduce one other household.',23,MUTED,max_h=110)
foot('Proposed recruitment plan. No society partnerships, recruited households, or user-test results are claimed.')

# 12
slide('Repeat use earns the right to grow',label='Pilot success and business hypothesis')
text(64,243,510,'Before expanding recruitment',29,TEAL,True,max_h=80)
text(64,317,510,'Target ≥80% completion without help after setup.<br/><br/>Target ≥50% return at the next bill cycle.<br/><br/>Investigate every incorrect recipient or unintended handoff.',24,NAVY,leading=30,max_h=260)
text(695,243,510,'What the family might pay for',29,TEAL,True,max_h=80)
text(695,317,510,'A proposed family subscription for recurring assistance and alerts. Pricing and willingness to pay need interviews and a paid pilot.',25,NAVY,max_h=155)
text(695,511,510,'Track cost per completed task before choosing a price or scaling paid acquisition.',24,MUTED,max_h=100)
foot('All thresholds are proposed pilot goals. They are not observed results, revenue, or evidence of product-market fit.')

# 13
slide('Meera’s next bill should need less help',bg=NAVY,dark=True,label='The next chapter')
text(64,246,1100,'“Pay my electricity bill.”',57,WHITE,True,max_h=100)
text(64,384,1080,'Bolo Pay reads back the details, checks the request,<br/>and brings family into the conversation when needed.',30,LIGHT,max_h=110)
text(64,544,1080,'Our next step: 10 supervised families and a bill-provider partner.',26,GOLD,True,max_h=80)
foot('Before a public pilot: real-phone voice validation, authenticated family access, and verified bill retrieval and settlement.',LIGHT)

# 14
slide('Sources and evidence',label='Reference notes')
refs=[
('UNFPA · India Ageing Report 2023','149 million people aged 60+ in 2022, 347 million projected in 2050. Report p. 2.','https://india.unfpa.org/sites/default/files/pub-pdf/2023.10.03_iar_2023_rgb_web_revised__0.pdf'),
('MoSPI · Comprehensive Modular Survey: Telecom, 2025','85.5% of households possessed at least one smartphone. Jan-Mar 2025 survey, release 29 May 2025.','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2132330'),
('Prototype evidence · repository records','tests/test_set.json and recorded risk evaluation. Live Sarvam results: docs/provider_smoke_results.json, 29 Nov 2026.','https://github.com/yuval728/BolPay/tree/build/bol-pay-idea'),
('Provider contracts · Sarvam REST documentation','Speech-to-text transcription and text-to-speech JSON audio contract. Availability and pricing can change.','https://docs.sarvam.ai/api-reference/text-to-speech/convert'),
]
y=235
for head,body,url in refs:
    text(64,y,1130,head,21,TEAL,True,max_h=35)
    text(64,y+38,1130,body,18,NAVY,max_h=55)
    text(64,y+70,1130,f'<link href="{escape(url)}" color="{TEAL}">{escape(url)}</link>',13,MUTED,max_h=35)
    y+=98
foot('Illustrative persona and dialogue are scripted. Market figures describe populations, not adoption. Launch targets and pricing are hypotheses.')

c.save()
print(f'{OUT}\nSlides: {page_no}\nNative text blocks: {len(checks)}')
