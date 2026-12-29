import os
import sys
from fpdf import FPDF

def clean(text):
    if not isinstance(text, str):
        text = str(text)
    return (
        text.replace("—", "--")
        .replace("–", "-")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("•", "*")
        .replace("…", "...")
        .replace("₹", "Rs ")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "*")
        .replace("\u2026", "...")
    )

class InvestorGuidePDF(FPDF):
    def __init__(self):
        super().__init__(orientation='P', unit='mm', format='A4')
        self.set_margins(16, 16, 16)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self):
        self.set_font('helvetica', 'B', 8)
        self.set_text_color(100, 115, 130)
        self.cell(0, 6, clean('TALKLY AI - INVESTOR DEMO & PITCH PLAYBOOK'), align='L')
        self.set_font('helvetica', '', 8)
        self.cell(0, 6, clean('CONFIDENTIAL - INVESTOR PRESENTATION GUIDE'), align='R')
        self.ln(6)
        self.set_draw_color(210, 220, 235)
        self.set_line_width(0.3)
        self.line(16, 16, 194, 16)
        self.ln(3)

    def footer(self):
        self.set_y(-14)
        self.set_font('helvetica', '', 8)
        self.set_text_color(130, 140, 155)
        self.set_draw_color(210, 220, 235)
        self.set_line_width(0.3)
        self.line(16, 283, 194, 283)
        self.cell(0, 8, clean('Talkly AI by Novalantis | Proprietary Voice Telephony & Conversational AI'), align='L')
        self.cell(0, 8, f'Page {self.page_no()} of {{nb}}', align='R')

    def title_card(self, title, subtitle, duration_text):
        self.set_fill_color(240, 245, 255)
        self.set_draw_color(180, 205, 240)
        self.set_line_width(0.4)
        self.rect(16, self.get_y(), 178, 26, 'FD')

        self.set_xy(20, self.get_y() + 3)
        self.set_font('helvetica', 'B', 14)
        self.set_text_color(15, 35, 75)
        self.cell(0, 6, clean(title))
        self.ln(6)

        self.set_x(20)
        self.set_font('helvetica', '', 9)
        self.set_text_color(70, 85, 105)
        self.cell(0, 5, clean(subtitle))
        self.ln(5)

        self.set_x(20)
        self.set_font('helvetica', 'B', 8.5)
        self.set_text_color(25, 110, 225)
        self.cell(0, 5, clean(duration_text))
        self.ln(9)

    def section_header(self, tag, title, bg_color=(235, 242, 255), text_color=(20, 50, 110)):
        self.ln(2)
        self.set_fill_color(*bg_color)
        self.set_draw_color(190, 210, 240)
        self.set_line_width(0.3)
        self.rect(16, self.get_y(), 178, 7.5, 'FD')

        self.set_xy(19, self.get_y() + 1.2)
        self.set_font('helvetica', 'B', 9.5)
        self.set_text_color(*text_color)
        self.cell(0, 5, clean(f"{tag}: {title}"))
        self.ln(7.5)

    def sub_header(self, title):
        self.set_font('helvetica', 'B', 9)
        self.set_text_color(30, 45, 70)
        self.cell(0, 5, clean(title))
        self.ln(5)

    def body_text(self, text):
        self.set_font('helvetica', '', 8.5)
        self.set_text_color(45, 55, 70)
        self.multi_cell(0, 4.3, clean(text))
        self.ln(1.5)

    def script_box(self, label, script_text):
        clean_s = clean(script_text)
        self.set_fill_color(250, 252, 255)
        self.set_draw_color(200, 215, 235)
        self.set_line_width(0.3)
        y_start = self.get_y()
        self.set_font('helvetica', 'I', 8.5)
        self.set_text_color(30, 40, 60)
        
        lines = len(clean_s) // 85 + clean_s.count('\n') + 2
        box_h = max(14, lines * 4.2 + 6)
        
        if y_start + box_h > 275:
            self.add_page()
            y_start = self.get_y()

        self.rect(16, y_start, 178, box_h, 'FD')
        self.set_xy(19, y_start + 2)
        self.set_font('helvetica', 'B', 8)
        self.set_text_color(25, 110, 225)
        self.cell(0, 4, clean(f"[SPEAKING SCRIPT - {label.upper()}]"))
        self.ln(4.5)
        
        self.set_x(19)
        self.set_font('helvetica', 'I', 8.5)
        self.set_text_color(30, 40, 60)
        self.multi_cell(172, 4.2, f'"{clean_s}"')
        self.set_y(y_start + box_h + 2)

    def callout_box(self, title, items, color_type="blue"):
        if color_type == "green":
            fill_c = (240, 253, 244)
            draw_c = (187, 247, 208)
            title_c = (22, 101, 52)
        elif color_type == "amber":
            fill_c = (255, 251, 235)
            draw_c = (254, 240, 138)
            title_c = (146, 64, 14)
        else:
            fill_c = (240, 246, 255)
            draw_c = (191, 219, 254)
            title_c = (30, 64, 175)

        y_start = self.get_y()
        box_h = 7 + len(items) * 4.5
        if y_start + box_h > 275:
            self.add_page()
            y_start = self.get_y()

        self.set_fill_color(*fill_c)
        self.set_draw_color(*draw_c)
        self.set_line_width(0.3)
        self.rect(16, y_start, 178, box_h, 'FD')

        self.set_xy(19, y_start + 2)
        self.set_font('helvetica', 'B', 8.5)
        self.set_text_color(*title_c)
        self.cell(0, 4.5, clean(title))
        self.ln(4.5)

        self.set_font('helvetica', '', 8.2)
        self.set_text_color(40, 50, 65)
        for item in items:
            self.set_x(21)
            self.cell(4, 4.2, "-")
            self.set_x(25)
            self.cell(0, 4.2, clean(item))
            self.ln(4.2)
        self.set_y(y_start + box_h + 2)

    def table_row(self, col1, col2, col3, is_header=False):
        if is_header:
            self.set_fill_color(225, 235, 250)
            self.set_font('helvetica', 'B', 8)
            self.set_text_color(20, 40, 80)
        else:
            self.set_fill_color(255, 255, 255)
            self.set_font('helvetica', '', 8)
            self.set_text_color(40, 50, 65)
        
        self.set_draw_color(210, 220, 235)
        h = 6
        self.cell(50, h, clean(col1), border=1, fill=True)
        self.cell(64, h, clean(col2), border=1, fill=True)
        self.cell(64, h, clean(col3), border=1, fill=True)
        self.ln(h)


def build_pdf():
    pdf = InvestorGuidePDF()
    pdf.alias_nb_pages()
    
    # ==================== PAGE 1: ROADMAP & OVERVIEW ====================
    pdf.add_page()
    pdf.title_card(
        "TALKLY AI - INVESTOR DEMO & PITCH PLAYBOOK",
        "The Complete Start-to-Finish Presentation Guide for Founders & Presenters",
        "Total Pitch Duration: 8 to 10 Minutes | Target Audience: Angel Investors, VCs & Enterprise Buyers"
    )

    pdf.section_header("1. THE 3-PHASE PRESENTATION ARCHITECTURE", "Where to Start, What to Show & Where to End")
    pdf.body_text(
        "A successful AI product demo is NOT a generic feature tour. It is a structured narrative where you prove a massive market pain, "
        "showcase the magic live on audio, prove technical moats that prevent copycats, and close on undeniable unit economics."
    )

    pdf.callout_box("THE 10-MINUTE PITCH ROADMAP AT A GLANCE", [
        "PHASE 1: THE START (0:00 - 2:00) | The Hook, The Leaky Lead Funnel & The Multi-Tenant Setup",
        "PHASE 2: THE CORE DEMO (2:00 - 6:30) | Live Phone Call on Speaker, Hesitation & Sales Flexibility Tests",
        "PHASE 3: POST-CALL PROOF (6:30 - 8:00) | Real-Time Dashboard Analytics & Instant WhatsApp Confirmation",
        "PHASE 4: THE END & CLOSE (8:00 - 10:00) | 10x Unit Economics, Moat Defense & Commercial Q&A"
    ], "blue")

    pdf.section_header("2. PRE-DEMO CHECKLIST", "Ensure Zero Glitches Before Walking Into the Room", bg_color=(254, 243, 199), text_color=(146, 64, 14))
    pdf.callout_box("CRITICAL SETUP REQUIREMENTS (Do 15 mins before demo)", [
        "1. Laptop Screen: Open http://localhost:3000 logged in as company admin on the /prompt page.",
        "2. Presenter Phone: Ensure phone ringer is ON, volume is MAX, and speakerphone is tested.",
        "3. Network: Connect to reliable 4G/5G mobile hotspot or stable Wi-Fi (avoid guest portals with login walls).",
        "4. WhatsApp: Ensure WhatsApp Web or mobile WhatsApp is open to show the instant confirmation message.",
        "5. Test Run: Run 1 single test call 10 minutes prior to confirm Plivo and Bakbak TTS audio pipeline is hot."
    ], "amber")

    pdf.section_header("3. ELEVATOR PITCH", "60-Second Opening Statement (Memorize This)")
    pdf.script_box("Opening Hook (Min 0:00 - 1:00)", 
        "Every consumer business in India--from real estate to banking and healthcare clinics--spends lakhs acquiring digital leads on Meta and Google. But over 65% of those leads are completely lost. Why? Because human telecalling teams take 4 to 12 hours to call back, suffer from 80% annual turnover, and cost Rs 30,000 per seat per month.\n\n"
        "Talkly is an Autonomous AI Voice Representative. In under 30 seconds from when a lead registers, Talkly initiates a natural phone call. It speaks fluent Hindi, Hinglish, and Indian English, qualifies buyer budgets, overcomes objections, and books site visits or doctor consultations directly into the CRM--followed by an instant WhatsApp confirmation. We reduce the cost per qualified conversation from Rs 25 to under Rs 2.50, delivering a 10x ROI on day one."
    )

    # ==================== PAGE 2: WHERE TO START ====================
    pdf.add_page()
    pdf.title_card(
        "PHASE 1: WHERE TO START THE DEMO (Minutes 0:00 to 2:00)",
        "Hooking the Investors & Demonstrating the Multi-Tenant Dashboard",
        "Screen Focus: Landing Page Stats -> Dashboard -> Prompt Builder (/prompt)"
    )

    pdf.section_header("STEP 1.1: SETTING THE CONTEXT", "Start on the High-Level Dashboard")
    pdf.body_text(
        "Where to Start: Open your laptop browser at http://localhost:3000. Do NOT start by talking about neural networks or code. "
        "Start with the enterprise problem: the speed-to-lead problem in Indian sales."
    )
    pdf.script_box("Context Setting",
        "Before I trigger a live call, let me show you how any company in India can deploy Talkly in under five minutes. "
        "Whether you are DLF selling apartments, Tata Capital offering personal loans, or Apollo Clinics booking consultations, "
        "Talkly operates on a 100% self-serve, multi-tenant architecture. No developers, no code changes."
    )

    pdf.section_header("STEP 1.2: SHOW THE DYNAMIC PROMPT BUILDER", "Navigate to /prompt")
    pdf.body_text(
        "Action: Click on the 'Prompt' navigation link. Scroll to the 'Dynamic Variables' and 'Industry Presets' section. "
        "Show how the offering variables work seamlessly across verticals."
    )
    pdf.callout_box("WHAT TO POINT OUT ON SCREEN 1 (/prompt)", [
        "1. Dynamic Variables: Point out {{offering}}, {{location}}, {{loan_amount}}, and {{customer_name}}.",
        "2. Vertical Presets: Toggle between Real Estate (BHK, Site Visits) and BFSI (Loan Amount, Tenure).",
        "3. Knowledge Base Tab: Point to verified company FAQs: 'When a customer asks about interest rates, amenities, or visiting hours, the AI pulls fact-checked answers from this Knowledge Base without hallucinating.'",
        "4. Anti-Repetition & Sales Rules: Explain that the engine enforces natural conversational hygiene."
    ], "blue")

    pdf.script_box("Transition to Live Call",
        "Any sales director can adjust their campaign offering or pricing right here, click Publish, and their AI callers are updated globally in real time. "
        "Now, let's see how this actually sounds on a real Indian phone line. I am going to call my own phone right now."
    )

    # ==================== PAGE 3: THE LIVE CALL (THE MAGIC) ====================
    pdf.add_page()
    pdf.title_card(
        "PHASE 2: THE LIVE DEMO CALL (Minutes 2:00 to 6:30)",
        "The Core Demonstration: Audio Speed, Natural Hinglish & Sales Flexibility",
        "Screen Focus: /leads Page -> Trigger Call -> Phone on SPEAKER"
    )

    pdf.section_header("STEP 2.1: TRIGGERING THE LIVE CALL", "Instant Telephony Dispatch (<30 Seconds)")
    pdf.body_text(
        "Action: Navigate to the Leads page (/leads) or click Quick Call. Enter your phone number in front of the investors. "
        "Click 'Call Now'. Put your phone directly in the center of the table and turn on SPEAKERPHONE."
    )
    pdf.callout_box("KEY TECHNICAL FEATS TO HIGHLIGHT AS THE PHONE RINGS", [
        "1. Speed to Call: The call connects in under 15 seconds through our direct Plivo SIP trunking.",
        "2. Instant Audio Welcome (78ms): As soon as you pick up, the welcome greeting plays in under 80 milliseconds--zero awkward dead air or robotic delays.",
        "3. Authentic Voice Quality: Listen to the cadence--it uses Indian urban cadence, not an American robotic bot."
    ], "green")

    pdf.section_header("STEP 2.2: THE 3 SCRIPTED TESTS", "Showcase Conversational Superpowers")
    pdf.body_text(
        "Do NOT have a generic conversation. You must intentionally test three edge cases that break generic AI bots to show Talkly's engineering moats:"
    )

    pdf.sub_header("TEST 1: The Hesitation Buffer Test (Handling pauses without cutting off)")
    pdf.script_box("Conversation Dialogue - Hesitation Test",
        "AI: 'Namaste Shivam ji, main Novalantis ki taraf se call kar raha hoon aapki property inquiry ke silsile mein. Kya abhi 2 minute baat ho sakti hai?'\n"
        "YOU: 'Haan boliye.'\n"
        "AI: 'Great! Aap property ke liye kya budget range dekh rahe hain?'\n"
        "YOU: 'Mera budget approx... (PAUSE FOR 1 FULL SECOND)... 1 crore hai.'\n"
        "AI: 'Samajh gaya! 1 crore ke budget mein hamare paas bahut shaandaar options hain.'"
    )
    pdf.body_text(
        "Investor Note to say aloud: 'Notice that? Generic bots cut you off when you hesitate on words like approx or lagbhag. "
        "Talkly uses smart trailing hesitation buffering so it waits for the human to finish naturally.'"
    )

    pdf.sub_header("TEST 2: The Sales Flexibility Test (Never Reject a Buyer)")
    pdf.script_box("Conversation Dialogue - Flexibility Test",
        "AI: 'Kya aap 3BHK dekh rahe hain ya Villa?'\n"
        "YOU: 'Nahi, mujhe 2BHK chahiye.'\n"
        "AI: 'Ji bilkul! Hamare paas 2BHK ke bhi behtareen units uplabdh hain. Aap kaun si location pasand karenge?'"
    )
    pdf.body_text(
        "Investor Note to say aloud: 'Traditional chatbots say: We only sell 3BHK and hang up, losing a Rs 1 Crore lead. "
        "Talkly has sales psychology built-in: it never rejects an inquiry, warmly accepts the variant, and continues qualifying.'"
    )

    pdf.sub_header("TEST 3: The Slot Booking & Clean Hangup")
    pdf.script_box("Conversation Dialogue - Booking & Closing",
        "YOU: 'Main Friday subah 10 baje site visit par aaunga.'\n"
        "AI: 'Bahut badhiya! Aapki site visit Friday subah 10:00 baje ke liye schedule kar di gayi hai. Saari details WhatsApp par bhej di gayi hain. Dhanyavaad, shubh din!' (AI automatically hangs up)."
    )

    # ==================== PAGE 4: POST-CALL & WHERE TO END ====================
    pdf.add_page()
    pdf.title_card(
        "PHASE 3: WHERE TO END (Minutes 6:30 to 10:00)",
        "Instant CRM Sync, Automated WhatsApp Delivery & The 10x ROI Case",
        "Screen Focus: Dashboard Call Detail -> WhatsApp Notification -> Unit Economics Table"
    )

    pdf.section_header("STEP 3.1: REFRESH DASHBOARD & SHOW LIVE ANALYTICS", "From Voice Audio to Structured CRM Data")
    pdf.body_text(
        "Action: Refresh http://localhost:3000/calls. Click directly into the call you just completed. "
        "Show the investor how the conversation was instantly converted into business intelligence."
    )
    pdf.callout_box("WHAT TO POINT OUT IN THE CALL DETAIL MODAL", [
        "1. Full Dual-Speaker Transcript: Complete verbatim dialogue categorized by AI and Customer.",
        "2. Sentiment Analysis: Automatically classified as POSITIVE with high purchase intent.",
        "3. Lead Status Tag: Transitioned from 'Uncontacted' to 'Qualified / Appointment Booked'.",
        "4. Extracted Actionables: Budget: Rs 1 Cr | Unit: 2BHK | Scheduled Visit: Friday 10:00 AM."
    ], "blue")

    pdf.section_header("STEP 3.2: SHOW THE WHATSAPP MESSAGE", "The Omnichannel Follow-Up")
    pdf.body_text(
        "Action: Pick up your mobile phone and show your WhatsApp screen to the investors."
    )
    pdf.script_box("WhatsApp Closing Line",
        "While we were looking at the dashboard, Talkly's Meta Cloud API automatically dispatched this personalized WhatsApp message to the customer's phone: "
        "'Thank you Shivam ji! Your site visit is confirmed for Friday at 10:00 AM. Location coordinates and project brochure attached.' "
        "In under 3 minutes, an uncontacted cold lead became a qualified, scheduled site visit on our calendar without a single human touchpoint."
    )

    pdf.section_header("STEP 3.3: WHERE TO END -- THE FINANCIAL ROI", "The 10x Unit Economics Comparison")
    pdf.body_text(
        "Close your presentation on this exact comparison. Investors invest in margins and scalable ROI, not just technology."
    )

    pdf.table_row("METRIC", "HUMAN TELECALLING FLOOR", "TALKLY AI VOICE AGENT", is_header=True)
    pdf.table_row("Cost per 1,000 Connected Calls", "Rs 25,000 - Rs 35,000", "Rs 2,000 - Rs 3,500 (10x Cheaper)")
    pdf.table_row("Speed to First Contact", "4 to 12 Hours Average", "< 30 Seconds Instant")
    pdf.table_row("Daily Calling Capacity", "60 to 80 calls per caller", "100,000+ Parallel Calls")
    pdf.table_row("Annual Employee Turnover", "60% - 80% (Constant hiring)", "Zero Turnover / Always Trained")
    pdf.table_row("Operational Hours", "10 AM - 6 PM (Mon-Sat)", "24/7 / 365 (Never misses a lead)")
    pdf.table_row("Data Accuracy in CRM", "Inconsistent / Manual entry", "100% Verbatim Transcripts & Audio")

    # ==================== PAGE 5: Q&A BATTLECARD & PITFALLS ====================
    pdf.add_page()
    pdf.title_card(
        "INVESTOR Q&A BATTLECARD & DEFENSE STRATEGY",
        "How to Answer Tough Technical, Competitive & Financial Questions",
        "Review These Common Investor Objections Before the Meeting"
    )

    pdf.section_header("OBJECTION 1", "'Why won't OpenAI or Twilio kill you?'")
    pdf.body_text(
        "ANSWER: 'OpenAI and Twilio provide raw infrastructure--APIs, not business solutions. Enterprise clients don't want raw APIs; "
        "they want qualified leads, CRM synchronization, WhatsApp follow-ups, and sales intelligence. Talkly is the full vertical operating system. "
        "Furthermore, generic models stumble on Indian Hinglish, currency units (lakhs/crores), and sales negotiations--our pre-warmed streaming pipeline "
        "and Indian business domain intelligence are built specifically for high conversion.'"
    )

    pdf.section_header("OBJECTION 2", "'How do you achieve such low latency? Doesn't the user notice it's an AI?'")
    pdf.body_text(
        "ANSWER: 'Our total turn latency is under 1.4 seconds, with the first greeting playing in under 80 milliseconds. "
        "We achieve this by decoupling STT, LLM, and TTS with hot TLS connections: Sarvam AI STT transcribes in 80ms, OpenAI streams the first clause, "
        "and Bakbak TTS synthesizes the first words while the rest of the sentence is still generating. "
        "Because humans naturally pause for 0.8 to 1.2 seconds on phone calls, Talkly feels completely natural.'"
    )

    pdf.section_header("OBJECTION 3", "'What is your Go-To-Market (GTM) and Pricing Model?'")
    pdf.body_text(
        "ANSWER: 'We target high ticket-size verticals where lead acquisition costs are steep: Real Estate, BFSI (Personal/Business Loans), "
        "and Healthcare. In real estate, converting just 2 additional buyer site visits per month pays for our entire platform for a year.\n"
        "Our model has two revenue streams: (1) Monthly SaaS platform subscription (Rs 9,999 - Rs 49,999/mo), and (2) Usage-based telephony billing "
        "(Rs 3.50 - Rs 5.00/connected minute), yielding a healthy 55%+ gross margin over underlying infrastructure costs.'"
    )

    pdf.section_header("THE 3 GOLDEN RULES FOR TOMORROW'S MEETING", "Key Behavioral Guidelines", bg_color=(254, 242, 242), text_color=(153, 27, 27))
    pdf.callout_box("FOUNDER RULES IN THE ROOM", [
        "RULE 1: Stay Calm & Speak Confidently. If the phone rings an extra 3 seconds, smile and say: 'Connecting via Plivo carrier route.'",
        "RULE 2: Keep the Test Call Under 2 Minutes. Do not drag the phone call into a 10-minute chat. Qualify, ask for 2BHK, book the slot, and hang up.",
        "RULE 3: End on the Numbers. Always transition immediately from the WhatsApp ping into the 10x ROI comparison table."
    ], "amber")

    # Output to repo root regardless of where the script is invoked from
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    output_path = os.path.join(root_dir, "Talkly_Investor_Demo_Presentation_Guide.pdf")
    pdf.output(output_path)
    print(f"PDF generated successfully at: {output_path}")

if __name__ == "__main__":
    build_pdf()
