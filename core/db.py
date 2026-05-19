# core/db.py
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import json

Base = declarative_base()

class JobListing(Base):
    __tablename__ = 'jobs'
    id = Column(Integer, primary_key=True)
    url = Column(String(500), unique=True)
    title = Column(String(200))
    company = Column(String(200))
    portal = Column(String(50))
    location = Column(String(200))
    salary = Column(String(100))
    job_type = Column(String(50))
    work_mode = Column(String(50))
    description_text = Column(Text)
    match_score = Column(Float)
    selection_decision = Column(String(20))
    decision_reason = Column(Text)
    missing_requirements = Column(Text)
    date_found = Column(DateTime, default=datetime.now)
    current_status = Column(String(20), default="pending")

class ApplicationRecord(Base):
    __tablename__ = 'applications'
    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey('jobs.id'))
    application_date = Column(DateTime, default=datetime.now)
    submission_status = Column(String(20))
    cover_letter_text = Column(Text)
    form_data_json = Column(Text)
    verification_result = Column(String(200))
    job = relationship("JobListing")

class DailyReport(Base):
    __tablename__ = 'daily_reports'
    id = Column(Integer, primary_key=True)
    report_date = Column(DateTime, default=datetime.now)
    total_found = Column(Integer)
    new_listings = Column(Integer)
    scored_count = Column(Integer)
    submitted_count = Column(Integer)
    skipped_count = Column(Integer)
    failed_count = Column(Integer)
    top_job_title = Column(String(200))
    top_job_company = Column(String(200))
    top_match_score = Column(Float)

class DataManager:
    def __init__(self, db_path="jobhuntai.db"):
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        # Expose models for callers using DataManager as a namespace.
        self.JobListing = JobListing
        self.ApplicationRecord = ApplicationRecord
        self.DailyReport = DailyReport
    
    def save_listing(self, job_data):
        session = self.Session()
        try:
            listing = JobListing(
                url=job_data['url'],
                title=job_data['title'],
                company=job_data['company'],
                portal=job_data['portal'],
                location=job_data.get('location', ''),
                salary=job_data.get('salary', ''),
                job_type=job_data.get('job_type', ''),
                work_mode=job_data.get('work_mode', ''),
                description_text=job_data.get('description_text', '')
            )
            session.add(listing)
            session.commit()
            return listing.id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def listing_exists(self, url):
        session = self.Session()
        exists = session.query(JobListing).filter_by(url=url).first() is not None
        session.close()
        return exists
    
    def get_pending_listings(self):
        session = self.Session()
        listings = session.query(JobListing).filter_by(current_status="pending").all()
        session.close()
        return listings
    
    def update_listing_status(self, job_id, status, score=None, decision=None, reason=None):
        session = self.Session()
        listing = session.query(JobListing).filter_by(id=job_id).first()
        if listing:
            listing.current_status = status
            if score is not None:
                listing.match_score = score
            if decision is not None:
                listing.selection_decision = decision
            if reason is not None:
                listing.decision_reason = reason
            session.commit()
        session.close()
    
    def save_application(self, job_id, cover_letter, form_data):
        session = self.Session()
        try:
            app = ApplicationRecord(
                job_id=job_id,
                submission_status="submitted",
                cover_letter_text=cover_letter,
                form_data_json=json.dumps(form_data)
            )
            session.add(app)
            session.commit()
            return app.id
        finally:
            session.close()
    
    def get_today_summary(self):
        session = self.Session()
        today = datetime.now().date()
        listings_today = session.query(JobListing).filter(
            JobListing.date_found >= today
        ).count()
        applied_today = session.query(ApplicationRecord).filter(
            ApplicationRecord.application_date >= today
        ).count()
        session.close()
        return {"found": listings_today, "applied": applied_today}
    
    def save_daily_summary(self, report_data):
        session = self.Session()
        report = DailyReport(**report_data)
        session.add(report)
        session.commit()
        session.close()