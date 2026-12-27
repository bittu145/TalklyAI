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
        .replace("\u20b9", "Rs ")
    )

class SimpleInvestorGuidePDF(FPDF):
    def __init__(self):
        super().__init__(orientation='P', unit='mm', format='A4')
        self.set_margins(16, 16, 16)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self):
        self.set_font('helvetica', 'B', 8)
        self.set_text_color(90, 105, 125)
        self.cell(0, 6, clean('TALKLY AI - INVESTOR DEMO SCRIPT (SIMPLE ENGLISH)'), align='L')
        self.set_font('helvetica', '', 8)
        self.cell(0, 6, clean('WORD-FOR-WORD PRESENTATION GUIDE'), align='R')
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
        self.cell(0, 8, clean('Talkly AI - Confidential Investor Demo Script | Easy English Edition'), align='L')
        self.cell(0, 8, f'Page {self.page_no()} of {{nb}}', align='R')

    def title_card(self, title, subtitle, duration_text):
        self.set_fill_color(240, 245, 255)
        self.set_draw_color(180, 205, 240)
        self.set_line_width(0.4)
        self.rect(16, self.get_y(), 178, 25, 'FD')

        self.set_xy(20, self.get_y() + 3)
        self.set_font('helvetica', 'B', 13.5)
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

    def step_header(self, step_num, step_title, time_text):
        self.ln(2)
        self.set_fill_color(235, 243, 255)
        self.set_draw_color(185, 208, 240)
        self.set_line_width(0.3)
        self.rect(16, self.get_y(), 178, 8, 'FD')

        self.set_xy(19, self.get_y() + 1.5)
        self.set_font('helvetica', 'B', 9.5)
        self.set_text_color(15, 45, 105)
        self.cell(130, 5, clean(f"STEP {step_num}: {step_title}"))
        self.set_font('helvetica', 'B', 8.5)
        self.set_text_color(25, 110, 225)
        self.cell(42, 5, clean(time_text), align='R')
        self.ln(8)

    def context_box(self, screen_url, action_text):
        self.set_fill_color(248, 250, 253)
        self.set_draw_color(215, 225, 240)
        self.set_line_width(0.2)
        y = self.get_y()
        self.rect(16, y, 178, 12, 'FD')

        self.set_xy(19, y + 1.5)
        self.set_font('helvetica', 'B', 8)
        self.set_text_color(50, 65, 85)
        self.cell(0, 4, clean(f"SCREEN: {screen_url}"))
        self.ln(4.5)

        self.set_x(19)
        self.set_font('helvetica', '', 8)
        self.set_text_color(80, 95, 115)
        self.cell(0, 4, clean(f"ACTION: {action_text}"))
        self.ln(6.5)

    def speech_script(self, text_lines):
        self.set_fill_color(255, 255, 255)
        self.set_draw_color(200, 218, 242)
        self.set_line_width(0.4)
        
        y_start = self.get_y()
        total_text = " ".join(text_lines)
        approx_lines = len(total_text) // 80 + len(text_lines) + 1
        box_h = max(18, approx_lines * 4.4 + 7)

        if y_start + box_h > 275:
            self.add_page()
            y_start = self.get_y()

        self.rect(16, y_start, 178, box_h, 'FD')

        self.set_xy(19, y_start + 2.5)
        self.set_font('helvetica', 'B', 8.5)
        self.set_text_color(20, 95, 200)
        self.cell(0, 4, clean("WHAT TO SAY (WORD-FOR-WORD IN SIMPLE ENGLISH):"))
        self.ln(5)

        self.set_font('helvetica', '', 9)
        self.set_text_color(25, 35, 50)
        for line in text_lines:
            self.set_x(20)
            self.cell(3, 4.4, clean("-"))
            self.set_x(24)
            self.multi_cell(166, 4.4, clean(f'"{line}"'))
            self.ln(0.5)

        self.set_y(y_start + box_h + 2)

    def callout_box(self, title, items, color="blue"):
        if color == "green":
            f_c, d_c, t_c = (240, 253, 244), (187, 247, 208), (22, 101, 52)
        elif color == "amber":
            f_c, d_c, t_c = (255, 251, 235), (254, 240, 138), (146, 64, 14)
        else:
            f_c, d_c, t_c = (240, 246, 255), (191, 219, 254), (30, 64, 175)

        y = self.get_y()
        box_h = 7 + len(items) * 4.3
        if y + box_h > 275:
            self.add_page()
            y = self.get_y()

        self.set_fill_color(*f_c)
        self.set_draw_color(*d_c)
        self.set_line_width(0.3)
        self.rect(16, y, 178, box_h, 'FD')

        self.set_xy(19, y + 2)
        self.set_font('helvetica', 'B', 8.5)
        self.set_text_color(*t_c)
        self.cell(0, 4, clean(title))
        self.ln(4.5)

        self.set_font('helvetica', '', 8.2)
        self.set_text_color(35, 45, 60)
        for item in items:
            self.set_x(21)
            self.cell(3, 4.1, "-")
            self.set_x(25)
            self.cell(0, 4.1, clean(item))
            self.ln(4.1)

        self.set_y(y + box_h + 2)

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
        h = 5.8
        self.cell(50, h, clean(col1), border=1, fill=True)
        self.cell(64, h, clean(col2), border=1, fill=True)
        self.cell(64, h, clean(col3), border=1, fill=True)
        self.ln(h)


def build_simple_pdf():
    pdf = SimpleInvestorGuidePDF()
    pdf.alias_nb_pages()

    # ==================== PAGE 1: INTRO & DASHBOARD GLANCE ====================
    pdf.add_page()
    pdf.title_card(
        "TALKLY AI - INVESTOR DEMO SCRIPT (SIMPLE ENGLISH)",
        "Easy-to-Speak Word-for-Word Guide for Tomorrow's Meeting",
        "Presentation Duration: 8 to 10 Minutes | Simple Sentences & Clear Language"
    )

    pdf.callout_box("BEFORE YOU ENTER THE ROOM (5-MINUTE CHECKLIST)", [
        "1. Open http://localhost:3000 in your browser, ready on the landing page.",
        "2. Keep your mobile phone on your desk, ringer ON, volume at MAX, and speaker ready.",
        "3. Have WhatsApp open on your phone so you can show the confirmation message immediately.",
        "4. Speak slowly and calmly. Use short, simple sentences. You do not need big words."
    ], "amber")

    pdf.step_header("1", "THE LANDING PAGE (WHERE TO START)", "Minute 0:00 - 1:30")
    pdf.context_box("http://localhost:3000 (Homepage)", "Keep the landing page open on your laptop. Point to the screen.")

    pdf.speech_script([
        "Hello everyone. Today I am showing you our Autonomous AI Voice Platform.",
        "In India, when a customer fills an online form, companies take 4 to 12 hours to call them back.",
        "Because of this delay, 60% of interested leads are completely lost.",
        "Our AI solves this problem: as soon as a lead comes in, our AI calls them in under 30 seconds.",
        "It speaks natural Hindi, Hinglish, and English, qualifies the customer, and books appointments automatically."
    ])

    pdf.step_header("2", "THE DASHBOARD (A QUICK 20-SECOND GLANCE)", "Minute 1:30 - 2:00")
    pdf.context_box("http://localhost:3001/dashboard (After Login)", "Log in as boss9877082909@gmail.com / password123456. DO NOT explain every number.")

    pdf.speech_script([
        "Once logged in, the business sees their live calling performance here--total inquiries, connected calls, and the booking rate.",
        "This account is configured for a Healthcare Clinic to confirm patient appointments, but it works for any industry.",
        "Now, let me show you how campaigns and inbound calling work."
    ])

    # ==================== PAGE 2: CAMPAIGNS & INBOUND CALLS ====================
    pdf.add_page()
    pdf.title_card(
        "CORE CAPABILITIES: CAMPAIGNS, INBOUND & CUSTOM AGENTS",
        "Explaining Outbound Scale, 24/7 Helpline Support & Custom Presets",
        "Focus: /campaigns -> /inbound-calls -> /prompt"
    )

    pdf.step_header("3", "CAMPAIGN MANAGEMENT (OUTBOUND AT SCALE)", "Minute 2:00 - 2:45")
    pdf.context_box("http://localhost:3001/campaigns", "Click on 'Campaigns' in the left menu. Show the clean campaign view.")

    pdf.speech_script([
        "In Campaigns, businesses can upload an Excel sheet with 1,000 or 10,000 leads and launch automated outbound calling with one click.",
        "The AI calls leads in parallel, qualifies their requirements, and automatically updates their status in the CRM.",
        "It eliminates the need for large manual calling teams."
    ])

    pdf.step_header("4", "INBOUND CALLING (24/7 CUSTOMER HELPLINE)", "Minute 2:45 - 3:30")
    pdf.context_box("http://localhost:3001/inbound-calls", "Click on 'Inbound Calls' in the left menu. Show total calls & 94% answered rate.")

    pdf.speech_script([
        "Talkly also works in reverse for incoming customer calls.",
        "When customers call a business helpline, our AI answers in 1 second, 24/7, with zero waiting time on hold.",
        "It answers questions, handles inquiries, and books appointments just like a human receptionist.",
        "As you can see here, 94% of incoming patient calls were answered and screened automatically by the AI."
    ])

    pdf.step_header("5", "CUSTOM AI AGENTS & KNOWLEDGE BASE", "Minute 3:30 - 4:15")
    pdf.context_box("http://localhost:3001/prompt", "Click on 'AI Prompt'. Show the preset cards (Real Estate, Healthcare, BFSI) and Auto Build.")

    pdf.speech_script([
        "Here, companies can choose pre-built industry agents like Real Estate, Healthcare, or BFSI, or click 'Auto Build' to create a custom agent for their brand.",
        "And in the Knowledge Base, the company adds their verified prices, timings, and FAQs so the AI never gives wrong information.",
        "Now, let's see a real call live. I am going to call my own phone right now."
    ])

    # ==================== PAGE 3: THE LIVE CALL ====================
    pdf.add_page()
    pdf.title_card(
        "PHASE 2: THE LIVE DEMO CALL (THE MAGIC MOMENT)",
        "The Core 2-Minute Speakerphone Demonstration",
        "Focus: /leads Page -> Quick Call -> Phone on SPEAKERPHONE"
    )

    pdf.step_header("6", "THE LIVE PHONE CALL ON SPEAKER", "Minute 4:15 - 6:30")
    pdf.context_box("Navigate to /leads -> Quick Call Widget", "Enter your mobile phone number. Click 'Call Now'. Put phone in center of table on SPEAKERPHONE.")

    pdf.speech_script([
        "I am calling my mobile phone now. I am putting it on speaker so you can hear the conversation."
    ])

    pdf.callout_box("THE 3 SCRIPTED TESTS TO DEMONSTRATE (FOLLOW THIS EXACT DIALOGUE)", [
        "1. SPEED & GREETING: Notice how fast it rings (<15 sec) and greeting plays instantly without delay.",
        "2. HESITATION TEST: Say 'Mera budget approx... (pause 1 sec)... 1 crore hai.' (Show AI does not cut off).",
        "3. FLEXIBILITY TEST: Say 'Mujhe 3BHK nahi, 2BHK chahiye.' (Show AI warmly adapts to 2BHK).",
        "4. BOOKING & CLOSING: Say 'Friday subah 10 baje site visit book kar do.' (AI confirms and hangs up)."
    ], "green")

    pdf.speech_script([
        "PHONE RINGS AND YOU ANSWER ON SPEAKERPHONE:",
        "AI: 'Namaste Shivam ji, main Novalantis ki taraf se bol raha hoon... Kya abhi 2 minute baat karna convenient hai?'",
        "YOU SAY: 'Haan boliye.'",
        "AI: 'Aap kis tarah ka budget dekh rahe hain?'",
        "YOU SAY (PAUSE FOR 1 SECOND): 'Mera budget lagbhag... (pause 1 sec)... 1 crore hai.'",
        "(Whisper to investors: 'Notice it waited for me and did not cut me off.')",
        "AI: 'Samajh gaya! 1 crore ke budget me hamare paas bahut acche options hain. Kya aap 3BHK dekh rahe hain?'",
        "YOU SAY: 'Nahi, mujhe 2BHK chahiye.'",
        "AI: 'Ji bilkul! Hamare paas 2BHK ke bhi shandar options hain. Kya kal subah ya Friday aana sahi rahega?'",
        "(Whisper to investors: 'Notice it did not reject me. It adapted to 2BHK immediately.')",
        "YOU SAY: 'Friday subah 10 baje theek hai.'",
        "AI: 'Bahut badhiya! Aapki site visit Friday subah 10 baje ke liye book kar di gayi hai. Dhanyavaad, shubh din!'",
        "(AI concludes and hangs up automatically)."
    ])

    # ==================== PAGE 4: POST CALL & CLOSING ====================
    pdf.add_page()
    pdf.title_card(
        "PHASE 3: POST-CALL PROOF & WHERE TO END",
        "Showing Real-Time Data, WhatsApp Ping, and the 10x ROI Case",
        "Focus: /calls Page -> Mobile WhatsApp Screen -> Unit Economics"
    )

    pdf.step_header("7", "INSTANT DASHBOARD ANALYTICS", "Minute 6:30 - 7:15")
    pdf.context_box("http://localhost:3001/calls", "Refresh the page and click on the top call record.")

    pdf.speech_script([
        "The call just ended, and look at the dashboard in real time:",
        "1. Here is the complete transcript of what we spoke.",
        "2. The customer sentiment is automatically marked as Positive.",
        "3. And it captured the exact details: Budget 1 Crore, Requirement 2BHK, and Appointment Friday 10:00 AM."
    ])

    pdf.step_header("8", "THE WHATSAPP CONFIRMATION", "Minute 7:15 - 7:45")
    pdf.context_box("Your Mobile Phone Screen", "Hold up your phone and show the WhatsApp message to the investors.")

    pdf.speech_script([
        "And look at my phone.",
        "Within 5 seconds of the call ending, Talkly automatically sent this WhatsApp message to the customer with confirmed appointment details and the project brochure.",
        "In under 3 minutes, a cold lead was called, qualified, and booked on our calendar without a single human employee."
    ])

    pdf.step_header("9", "WHERE TO END: THE 10X ROI & BUSINESS NUMBERS", "Minute 7:45 - 9:00")
    pdf.context_box("Summary & Pitch Conclusion", "Show the cost comparison table below to the investors.")

    pdf.speech_script([
        "To finish, why is this a massive business opportunity?",
        "In India, a human telecaller costs Rs 25,000 to Rs 30,000 per month.",
        "A human can only make 60 to 80 calls a day. That is Rs 20 to Rs 25 per call.",
        "Talkly makes that exact call for under Rs 2.50.",
        "That is 10 times cheaper, runs 24 hours a day, and responds in under 30 seconds.",
        "Thank you so much. I would love to answer your questions."
    ])

    pdf.table_row("METRIC", "HUMAN TELECALLERS", "TALKLY AI AGENT", is_header=True)
    pdf.table_row("Cost per 1,000 Calls", "Rs 25,000 - Rs 30,000", "Rs 2,000 - Rs 2,500 (10x Cheaper)")
    pdf.table_row("Speed to Call Customer", "4 to 12 Hours", "Under 30 Seconds Instant")
    pdf.table_row("Daily Calling Capacity", "60 to 80 calls per person", "100,000+ Parallel Calls")
    pdf.table_row("Working Hours", "10 AM to 6 PM (6 days/week)", "24/7 / 365 (Never misses a lead)")

    # ==================== PAGE 5: Q&A CHEAT SHEET ====================
    pdf.add_page()
    pdf.title_card(
        "INVESTOR Q&A CHEAT SHEET (SIMPLE ENGLISH ANSWERS)",
        "Short, Confident Answers to Tough Questions",
        "Keep Answers to 1 or 2 Simple Sentences"
    )

    pdf.callout_box("QUESTION 1: 'Why can't someone just use OpenAI directly?'", [
        "SIMPLE ANSWER TO SAY: 'OpenAI only gives a raw API, not a business solution. Companies need telephony connection, CRM syncing, WhatsApp follow-ups, and Indian Hinglish handling. Talkly is the full business system ready on day one.'"
    ], "blue")

    pdf.callout_box("QUESTION 2: 'How do you handle Indian accents and Hinglish?'", [
        "SIMPLE ANSWER TO SAY: 'We use Indian voice models trained on local accents and mixed Hinglish. We also have smart number normalization, so when a customer says Rs 1 Crore or 2BHK, the AI understands it accurately.'"
    ], "blue")

    pdf.callout_box("QUESTION 3: 'How do you make money (Pricing)?'", [
        "SIMPLE ANSWER TO SAY: 'We have two revenue streams: First, a monthly software subscription of Rs 9,999 to Rs 49,999. Second, usage pricing of Rs 3.50 to Rs 5 per minute of calling, with strong 55%+ profit margins.'"
    ], "blue")

    pdf.callout_box("4 GOLDEN RULES FOR YOU DURING THE MEETING", [
        "1. Speak Slowly: Take your time. When you speak slowly, you look calm and in control.",
        "2. Keep the Call Short: Do not make the phone conversation long. Qualify, ask for 2BHK, book Friday, and hang up.",
        "3. Let the Phone Speak: When the AI speaks on speakerphone, smile and let the investors listen. The voice quality will sell itself.",
        "4. Stay Confident: You built a working, live product. Most founders only show PowerPoint slides. You are showing a REAL working phone call!"
    ], "green")

    # Output to repo root regardless of where the script is invoked from
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    output_path = os.path.join(root_dir, "Talkly_Investor_Demo_Master_Script.pdf")
    pdf.output(output_path)
    print(f"Simple English PDF generated successfully at: {output_path}")

if __name__ == "__main__":
    build_simple_pdf()
