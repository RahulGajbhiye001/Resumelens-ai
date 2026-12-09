# Import Flask, render_template, request, redirect, and url_for
from flask import Flask, render_template, request, redirect, url_for
from pypdf import PdfReader
import requests
import urllib.parse

# Initialize the Flask application
app = Flask(__name__)

# Universal ATS analyzer covering multiple industries if external AI is slow/busy
def universal_ats_analyzer(resume_text, user_text):
    combined = (resume_text + " " + user_text).lower()

    # Dictionary of keywords across different career fields
    domains = {
        "IT & Software": ["python", "java", "sql", "html", "css", "javascript", "flask", "react", "cloud", "api", "github", "software", "developer"],
        "Sales & Marketing": ["sales", "marketing", "seo", "social media", "lead generation", "crm", "campaign", "branding", "revenue", "client", "b2b"],
        "Finance & Accounting": ["accounting", "finance", "tally", "gst", "tax", "audit", "excel", "balance sheet", "budget", "banking", "investment"],
        "HR & Management": ["recruitment", "hr", "human resources", "payroll", "onboarding", "operations", "management", "leadership", "team", "kpi"],
        "Healthcare & Medical": ["patient", "clinical", "nursing", "hospital", "pharmacy", "diagnosis", "medical", "healthcare", "treatment", "care"],
        "Core Engineering": ["autocad", "solidworks", "manufacturing", "quality", "maintenance", "electrical", "mechanical", "civil", "site", "safety"],
        "Education & Teaching": ["teaching", "curriculum", "classroom", "students", "lesson", "mentoring", "academic", "training", "school", "college"]
    }

    # Detect which field matches the resume best
    detected_field = "General / Multi-Disciplinary"
    best_matches = []
    field_keywords = ["communication", "leadership", "teamwork", "management", "project", "analysis", "planning"]

    for field, keywords in domains.items():
        matches = [kw for kw in keywords if kw in combined]
        if len(matches) > len(best_matches):
            best_matches = matches
            detected_field = field
            field_keywords = keywords

    # Find missing keywords specific to the detected field
    found_display = [kw.upper() for kw in best_matches] if best_matches else [kw.upper() for kw in field_keywords if kw in combined]
    missing_display = [kw.upper() for kw in field_keywords if kw not in combined][:4]

    # Calculate ATS score based on matched skills and resume length
    word_count = len(combined.split())
    length_bonus = 15 if word_count > 80 else 5
    score = min(96, 45 + (len(found_display) * 7) + length_bonus)

    return f"""Detected Field: {detected_field}
ATS Score: {score}/100

Key Strengths Found:
- Relevant Field Skills: {', '.join(found_display) if found_display else 'Clear profile structure'}
- User Goal / Condition Checked: {user_text if user_text else 'Standard Field Review'}

Suggested Improvements for {detected_field}:
- Include high-impact industry keywords like: {', '.join(missing_display)}
- Highlight measurable achievements (numbers, targets met, or efficiency improved) relevant to {detected_field}."""

# Route 1: Main Upload Page
@app.route('/')
def home():
    return render_template('index.html')

# Route 2: Separate Full-Page Report Route
@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    # If someone opens /analyze directly without submitting, send them back to home
    if request.method == 'GET':
        return redirect(url_for('home'))

    # Get user's text/condition from the textarea
    user_text = request.form.get('user_text', '').strip()
    
    # Get uploaded PDF file and extract its text
    pdf_file = request.files.get('resume')
    pdf_text = ""

    if pdf_file and pdf_file.filename != '':
        reader = PdfReader(pdf_file)
        for page in reader.pages:
            pdf_text += page.extract_text() or ""

    # Universal prompt instructing AI to adapt to ANY career domain
    short_content = (pdf_text[:1500] + " | User Condition/Role: " + user_text).strip()
    prompt = (
        "You are an expert multi-industry HR recruiter. First identify the candidate's exact career field/domain "
        "(e.g., Finance, Medical, Marketing, Engineering, HR, Teaching, IT, etc.) from their resume. "
        "Then give a tailored response in clean plain text with: Detected Field, ATS Score out of 100, "
        "Key Strengths Found, and Suggested Improvements specific to their field and user instructions: "
        f"{short_content}"
    )
    encoded_prompt = urllib.parse.quote(prompt)

    # Try free AI API first, fallback to universal multi-domain analyzer
    try:
        url = f"https://pollinations.ai{encoded_prompt}"
        response = requests.get(url, timeout=15)

        if response.status_code == 200 and len(response.text.strip()) > 20:
            analysis_result = response.text.strip()
        else:
            analysis_result = universal_ats_analyzer(pdf_text, user_text)

    except Exception:
        analysis_result = universal_ats_analyzer(pdf_text, user_text)

    # Open the separate wide report.html page with the result
    return render_template('report.html', result=analysis_result)

# Run the Flask server
if __name__ == '__main__':
    app.run(debug=True)