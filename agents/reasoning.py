# agents/reasoning.py
import json
from core.groq_client import TextProcessor
from core.db import DataManager
from core.profile import get_profile_text
from loguru import logger

class ReasoningAgent:
    def __init__(self):
        self.processor = TextProcessor()
        self.db = DataManager()
    
    def evaluate_jobs(self, jobs):
        scored_jobs = []
        approved_jobs = []
        manual_review_jobs = []
        
        profile_text = get_profile_text()
        
        for idx, job in enumerate(jobs):
            logger.info(f"Evaluating job {idx+1}/{len(jobs)}: {job.get('title')}")
            
            evaluation = self._evaluate_single_job(profile_text, job)
            
            if evaluation:
                job['match_score'] = evaluation.get('score', 0)
                job['selection_decision'] = evaluation.get('decision', 'SKIP')
                job['decision_reason'] = evaluation.get('reason', '')
                job['missing_requirements'] = evaluation.get('missing_skills', [])
                
                self.db.update_listing_status(
                    job['id'], 
                    'evaluated',
                    score=evaluation.get('score'),
                    decision=evaluation.get('decision'),
                    reason=evaluation.get('reason')
                )
                
                scored_jobs.append(job)
                
                # For fresher profile, lower threshold to 60
                threshold = 60
                if evaluation.get('decision') == 'APPLY' and evaluation.get('score', 0) >= threshold:
                    if job.get('apply_type') == 'manual' or job.get('portal') in ['linkedin', 'glassdoor']:
                        manual_review_jobs.append(job)
                    else:
                        approved_jobs.append(job)
        
        # Sort by score
        approved_jobs.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        manual_review_jobs.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        
        return {
            'scored_jobs': scored_jobs,
            'approved_jobs': approved_jobs,
            'manual_review_jobs': manual_review_jobs
        }
    
    def _evaluate_single_job(self, profile_text, job):
        system_prompt = """You are an expert recruiter evaluating job fit for an entry-level/fresher candidate. 
        Be encouraging but realistic. Think step by step through each dimension.
        
        Important notes for fresher evaluation:
        - Experience requirement of 0-2 years is acceptable
        - Focus on learning opportunities and skill match
        - Training programs and internships are valuable
        - Return ONLY valid JSON with these fields:
        
        {
            "score": 0-100,
            "skills_score": 0-30,
            "experience_score": 0-20,
            "role_score": 0-20,
            "location_score": 0-10,
            "salary_score": 0-10,
            "company_score": 0-10,
            "decision": "APPLY or SKIP",
            "reason": "2-3 sentence explanation focusing on fit for fresher",
            "missing_skills": ["skill1", "skill2"],
            "confidence": "high or medium or low"
        }
        
        Scoring dimensions for fresher:
        - Skills match (30): Does candidate have the required skills? Be flexible - training can fill gaps
        - Experience match (20): 0-2 years experience requirements are fine
        - Role alignment (20): Does role match target roles including entry-level positions?
        - Location match (10): Is location acceptable? Remote/Hybrid preferred
        - Salary match (10): Fresher salaries typically lower, be flexible
        - Company fit (10): Does company offer learning/growth opportunities?
        
        Decision rules for fresher:
        - Score >= 60: APPLY (lowered from 70 for fresher)
        - Score 50-59: Consider if good learning opportunity
        - Score < 50: SKIP
        - If any keyword_avoid found in job description: SKIP regardless of score
        - If experience required > 3 years: SKIP (too senior for fresher)"""
        
        user_prompt = f"""Candidate Profile (Fresher/Entry Level):
        {profile_text}
        
        Job Description:
        Title: {job.get('title')}
        Company: {job.get('company')}
        Location: {job.get('location')}
        Work Mode: {job.get('work_mode', 'Not specified')}
        Job Type: {job.get('job_type', 'Not specified')}
        Salary: {job.get('salary', 'Not specified')}
        
        Full Job Description:
        {job.get('description_text', '')[:3000]}
        
        Evaluate this job for this entry-level candidate. Consider that the candidate is a fresher with 0 years of experience but strong technical skills.
        Think step by step about whether this is a good opportunity for a fresh graduate."""
        
        try:
            response = self.processor.process(system_prompt, user_prompt, structured_output=True)
            if response:
                evaluation = json.loads(response)
                return evaluation
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
        
        return None