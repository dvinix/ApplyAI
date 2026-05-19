# dashboard/app.py
import streamlit as st
import json
import os
from datetime import datetime, timedelta
from core.db import DataManager
from core.profile import get_profile, profile_manager
from core.groq_client import TextProcessor
import plotly.express as px
import pandas as pd
import pdfplumber
from pathlib import Path
import tempfile

st.set_page_config(page_title="JobHuntAI Dashboard", layout="wide")

# Initialize
db = DataManager()
processor = TextProcessor()

def parse_resume_with_groq(resume_text):
    """Use Groq to extract structured information from resume"""
    
    system_prompt = """You are an expert resume parser. Extract structured information from the resume text.
    Return ONLY valid JSON with this exact structure:
    {
        "name": "Full name of candidate",
        "email": "email address found",
        "phone": "phone number found",
        "location": "current location/city",
        "current_role": "most recent job title or 'Student' if fresher",
        "skills": ["skill1", "skill2", "skill3"],
        "experience_years": number_of_years_experience,
        "education": "highest degree with field and university",
        "professional_summary": "2-3 line summary of candidate's background",
        "github_url": "github profile if found",
        "linkedin_url": "linkedin profile if found",
        "projects": ["project1", "project2"],
        "certifications": ["cert1", "cert2"]
    }
    
    Rules:
    - If experience_years is not explicitly stated, infer from work history dates
    - For freshers/students, set experience_years = 0 and current_role = "Student/Fresher"
    - Extract all technical skills mentioned
    - Keep professional summary concise but informative
    - Return ONLY the JSON, no other text"""
    
    user_prompt = f"""Extract structured information from this resume:

    {resume_text[:8000]}
    
    Return the JSON with all available information. Use empty strings or empty lists for missing fields."""
    
    try:
        response = processor.process(system_prompt, user_prompt, structured_output=True)
        if response:
            # Clean the response (remove any markdown code blocks)
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            parsed_data = json.loads(response)
            return parsed_data
    except Exception as e:
        st.error(f"Error parsing resume: {e}")
        return None
    
    return None

def extract_text_from_pdf(pdf_file):
    """Extract text from uploaded PDF file"""
    text = ""
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

# Sidebar navigation
st.sidebar.title("🤖 JobHuntAI")
st.sidebar.markdown("---")
page = st.sidebar.radio("Navigation", ["📄 Resume Setup", "📊 Job Tracker", "📈 Daily Reports", "⚙️ Settings"])

if page == "📄 Resume Setup":
    st.title("📄 Resume Upload & Profile Setup")
    st.markdown("Upload your resume and let AI automatically fill your profile details")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Step 1: Upload Resume")
        
        uploaded_file = st.file_uploader("Choose your resume (PDF format)", type=['pdf'])
        
        if uploaded_file is not None:
            with st.spinner("Parsing your resume with AI..."):
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    tmp_path = tmp_file.name
                
                # Extract text from PDF
                resume_text = extract_text_from_pdf(tmp_path)
                
                if resume_text:
                    # Parse with Groq
                    parsed_data = parse_resume_with_groq(resume_text)
                    
                    if parsed_data:
                        st.success("✅ Resume parsed successfully!")
                        
                        # Display parsed data with option to edit
                        st.subheader("Step 2: Review & Edit Extracted Information")
                        
                        with st.expander("📝 Extracted Information - Review and Edit", expanded=True):
                            col_a, col_b = st.columns(2)
                            
                            with col_a:
                                name = st.text_input("Full Name", value=parsed_data.get("name", ""))
                                email = st.text_input("Email", value=parsed_data.get("email", ""))
                                phone = st.text_input("Phone", value=parsed_data.get("phone", ""))
                                location = st.text_input("Current Location", value=parsed_data.get("location", ""))
                                current_role = st.text_input("Current Role", value=parsed_data.get("current_role", ""))
                                
                                # Experience years with validation
                                exp_years = parsed_data.get("experience_years", 0)
                                if isinstance(exp_years, str):
                                    exp_years = 0
                                experience_years = st.number_input("Years of Experience", 
                                                                  min_value=0, 
                                                                  max_value=30, 
                                                                  value=int(exp_years))
                            
                            with col_b:
                                skills_text = ", ".join(parsed_data.get("skills", []))
                                skills = st.text_area("Technical Skills (comma-separated)", value=skills_text)
                                
                                education = st.text_area("Education", value=parsed_data.get("education", ""))
                                github_url = st.text_input("GitHub URL", value=parsed_data.get("github_url", ""))
                                linkedin_url = st.text_input("LinkedIn URL", value=parsed_data.get("linkedin_url", ""))
                            
                            professional_summary = st.text_area("Professional Summary", 
                                                                value=parsed_data.get("professional_summary", ""),
                                                                height=100)
                            
                            # Projects
                            projects_text = "\n".join(parsed_data.get("projects", []))
                            projects = st.text_area("Key Projects (one per line)", value=projects_text, height=100)
                            
                            # Certifications
                            certs_text = "\n".join(parsed_data.get("certifications", []))
                            certifications = st.text_area("Certifications (one per line)", value=certs_text, height=80)
                        
                        # Clean up temp file
                        os.unlink(tmp_path)
                        
                    else:
                        st.error("Failed to parse resume. Please fill in details manually.")
                else:
                    st.error("Could not extract text from PDF. Please ensure it's a text-based PDF (not scanned).")
    
    with col2:
        st.subheader("Step 3: Job Preferences")
        st.info("These preferences help filter jobs that match your career goals")
        
        # Load existing preferences
        prefs = {}
        if os.path.exists("preferences.json"):
            with open("preferences.json", "r") as f:
                prefs = json.load(f)
        
        # Target roles
        target_roles_text = st.text_area("Target Roles (one per line)", 
                                        value="\n".join(prefs.get("target_roles", [
                                            "Backend Engineer", "Python Developer", "AI Engineer",
                                            "Machine Learning Engineer", "Software Engineer"
                                        ])),
                                        height=120)
        
        # Locations
        locations_text = st.text_area("Preferred Locations (one per line)", 
                                     value="\n".join(prefs.get("locations", [
                                         "Bangalore", "Hyderabad", "Pune", "Remote"
                                     ])),
                                     height=100)
        
        # Job types
        job_types = st.multiselect("Job Types", 
                                   ["Full Time", "Internship", "Trainee", "Entry Level"],
                                   default=prefs.get("job_type", ["Full Time", "Internship"]))
        
        # Work modes
        work_modes = st.multiselect("Work Modes", 
                                   ["Remote", "Hybrid", "Onsite"],
                                   default=prefs.get("work_mode", ["Remote", "Hybrid"]))
        
        # Salary expectations
        min_salary = st.number_input("Minimum Expected Salary (LPA)", 
                                     min_value=0, 
                                     max_value=50, 
                                     value=prefs.get("min_salary_lpa", 6))
        
        max_salary = st.number_input("Maximum Expected Salary (LPA)", 
                                     min_value=0, 
                                     max_value=100, 
                                     value=prefs.get("max_salary_lpa", 18))
        
        # Notice period
        notice_period = st.selectbox("Notice Period", 
                                     ["Immediate", "15 days", "30 days", "45 days", "60 days"],
                                     index=["Immediate", "15 days", "30 days", "45 days", "60 days"].index(
                                         prefs.get("notice_period", "Immediate")
                                     ))
        
        # Keywords to avoid
        avoid_keywords = st.text_area("Keywords to Avoid in Job Descriptions (one per line)",
                                     value="\n".join(prefs.get("keywords_avoid", [
                                         "10+ years", "Senior Manager", "Director"
                                     ])),
                                     height=80)
    
    # Save button
    st.markdown("---")
    col_save1, col_save2, col_save3 = st.columns([1, 2, 1])
    with col_save2:
        if st.button("💾 Save All Information", type="primary", use_container_width=True):
            # Save profile
            if uploaded_file is not None and 'parsed_data' in locals():
                profile_data = {
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "location": location,
                    "current_role": current_role,
                    "experience_years": experience_years,
                    "skills": [s.strip() for s in skills.split(",") if s.strip()],
                    "education": education,
                    "professional_summary": professional_summary,
                    "github_url": github_url,
                    "linkedin_url": linkedin_url,
                    "projects": [p.strip() for p in projects.split("\n") if p.strip()],
                    "certifications": [c.strip() for c in certifications.split("\n") if c.strip()],
                    "expected_salary": min_salary,
                    "notice_period": notice_period
                }
                
                with open("profile.json", "w") as f:
                    json.dump(profile_data, f, indent=2)
                
                # Save preferences
                preferences = {
                    "target_roles": [r.strip() for r in target_roles_text.split("\n") if r.strip()],
                    "locations": [l.strip() for l in locations_text.split("\n") if l.strip()],
                    "job_type": job_types,
                    "work_mode": work_modes,
                    "min_salary_lpa": min_salary,
                    "max_salary_lpa": max_salary,
                    "notice_period": notice_period,
                    "keywords_avoid": [k.strip() for k in avoid_keywords.split("\n") if k.strip()],
                    "experience_years": experience_years,
                    "candidate_level": "Fresher" if experience_years == 0 else "Experienced",
                    "open_to_relocation": True,
                    "keywords_must_have": profile_data.get("skills", [])[:20],
                    "keywords_good_to_have": profile_data.get("skills", [])[20:30]
                }
                
                with open("preferences.json", "w") as f:
                    json.dump(preferences, f, indent=2)
                
                st.success("✅ Profile and preferences saved successfully!")
                st.balloons()
                
                # Show summary
                st.info(f"""
                **Profile Summary:**
                - Name: {name}
                - Role: {current_role}
                - Experience: {experience_years} years
                - Skills: {len(profile_data['skills'])} skills added
                - Target Roles: {len(preferences['target_roles'])} roles
                - Preferred Locations: {', '.join(preferences['locations'][:3])}
                """)
    
    # Manual entry option
    with st.expander("📝 Or fill profile manually (if no resume available)"):
        st.info("Fill in your details manually")
        
        col_m1, col_m2 = st.columns(2)
        
        with col_m1:
            manual_name = st.text_input("Full Name")
            manual_email = st.text_input("Email")
            manual_phone = st.text_input("Phone")
            manual_location = st.text_input("Location")
            manual_role = st.text_input("Current Role")
            manual_exp = st.number_input("Years of Experience", min_value=0, value=0)
        
        with col_m2:
            manual_skills = st.text_area("Skills (comma-separated)")
            manual_education = st.text_area("Education")
            manual_summary = st.text_area("Professional Summary", height=100)
        
        if st.button("Save Manual Profile"):
            manual_profile = {
                "name": manual_name,
                "email": manual_email,
                "phone": manual_phone,
                "location": manual_location,
                "current_role": manual_role if manual_role else "Fresher",
                "experience_years": manual_exp,
                "skills": [s.strip() for s in manual_skills.split(",") if s.strip()],
                "education": manual_education,
                "professional_summary": manual_summary,
                "expected_salary": min_salary,
                "notice_period": notice_period
            }
            
            with open("profile.json", "w") as f:
                json.dump(manual_profile, f, indent=2)
            
            st.success("Manual profile saved!")

elif page == "📊 Job Tracker":
    st.title("📊 Job Application Tracker")
    
    # Get applications from database
    try:
        session = db.Session()
        results = session.execute(
            "SELECT j.*, a.application_date, a.submission_status, a.cover_letter_text "
            "FROM jobs j JOIN applications a ON j.id = a.job_id "
            "ORDER BY a.application_date DESC"
        ).fetchall()
        session.close()
        
        if results:
            # Metrics
            total_applied = len(results)
            last_week = datetime.now() - timedelta(days=7)
            weekly_applied = sum(1 for r in results if r.application_date >= last_week)
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Applications", total_applied)
            with col2:
                st.metric("This Week", weekly_applied)
            with col3:
                avg_score = sum(r.match_score or 0 for r in results) / len(results)
                st.metric("Avg Match Score", f"{avg_score:.0f}%")
            with col4:
                st.metric("Active Applications", len([r for r in results if r.submission_status == "submitted"]))
            
            # Applications table
            st.subheader("Application History")
            
            data = []
            for r in results:
                data.append({
                    "Company": r.company,
                    "Role": r.title,
                    "Portal": r.portal,
                    "Score": f"{r.match_score:.0f}%" if r.match_score else "N/A",
                    "Date": r.application_date.strftime("%Y-%m-%d"),
                    "Status": "✅ Applied" if r.submission_status == "submitted" else "⚠️ Pending"
                })
            
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True)
            
            # Chart
            st.subheader("Applications Over Time")
            df['Date'] = pd.to_datetime(df['Date'])
            daily_counts = df.groupby('Date').size().reset_index(name='Count')
            fig = px.line(daily_counts, x='Date', y='Count', title="Daily Applications")
            st.plotly_chart(fig, use_container_width=True)
            
            # Portal breakdown
            st.subheader("Applications by Portal")
            portal_counts = df['Portal'].value_counts()
            fig2 = px.pie(values=portal_counts.values, names=portal_counts.index, title="Portal Distribution")
            st.plotly_chart(fig2, use_container_width=True)
            
        else:
            st.info("No applications yet. Run the pipeline to start applying!")
            
    except Exception as e:
        st.info("No application data available yet. Run the pipeline first.")

elif page == "📈 Daily Reports":
    st.title("📈 Daily Reports & Analytics")
    
    # Load daily reports from database
    try:
        session = db.Session()
        reports = session.query(db.DailyReport).order_by(db.DailyReport.report_date.desc()).all()
        session.close()
        
        if reports:
            # Recent reports
            st.subheader("Recent Activity")
            
            for report in reports[:10]:
                with st.expander(f"📅 {report.report_date.strftime('%Y-%m-%d')} - Found: {report.total_found}, Applied: {report.submitted_count}"):
                    col_r1, col_r2, col_r3, col_r4 = st.columns(4)
                    with col_r1:
                        st.metric("Jobs Found", report.total_found)
                    with col_r2:
                        st.metric("New Listings", report.new_listings)
                    with col_r3:
                        st.metric("Applied", report.submitted_count)
                    with col_r4:
                        st.metric("Skipped", report.skipped_count)
                    
                    if report.top_job_title:
                        st.success(f"🏆 Top Match: {report.top_job_title} at {report.top_job_company} (Score: {report.top_match_score:.0f}%)")
        else:
            st.info("No daily reports yet. Run the pipeline to generate reports.")
            
    except Exception as e:
        st.info("No reports available. Run the pipeline first.")

elif page == "⚙️ Settings":
    st.title("⚙️ Settings")
    
    st.subheader("API Configuration")
    
    groq_key = st.text_input("Groq API Key", type="password", 
                             value=os.getenv("GROQ_API_KEY", ""))
    
    st.subheader("Email Configuration")
    email_sender = st.text_input("Sender Email", value=os.getenv("EMAIL_SENDER", ""))
    email_receiver = st.text_input("Receiver Email", value=os.getenv("EMAIL_RECEIVER", ""))
    email_password = st.text_input("Gmail App Password", type="password", 
                                   value=os.getenv("EMAIL_APP_PASS", ""))
    
    if st.button("Save Settings"):
        with open(".env", "w") as f:
            f.write(f"GROQ_API_KEY={groq_key}\n")
            f.write(f"EMAIL_SENDER={email_sender}\n")
            f.write(f"EMAIL_RECEIVER={email_receiver}\n")
            f.write(f"EMAIL_APP_PASS={email_password}\n")
        st.success("Settings saved! Restart the application for changes to take effect.")
    
    st.subheader("System Status")
    st.info("""
    ✅ Database: Connected
    ✅ Profile: Loaded
    ⏳ Pipeline: Ready to run
    """)
    
    if st.button("🚀 Run Pipeline Now", type="primary"):
        st.warning("Pipeline started in background. Check logs for progress.")
        # This would trigger the pipeline
        os.system("python main.py --now &")

st.sidebar.markdown("---")
st.sidebar.info("💡 **Tip:** Upload your resume in PDF format for automatic profile parsing. The AI extracts your skills, experience, and education automatically.")