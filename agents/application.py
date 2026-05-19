# agents/application.py
from playwright.sync_api import sync_playwright
from core.groq_client import TextProcessor
from core.db import DataManager
from core.profile import get_profile
from loguru import logger
import time
import random
import json

class ApplicationAgent:
    def __init__(self):
        self.processor = TextProcessor()
        self.db = DataManager()
        self.profile = get_profile()
    
    def submit_applications(self, jobs):
        successful = []
        failed = []
        
        for idx, job in enumerate(jobs):
            logger.info(f"Submitting application {idx+1}/{len(jobs)}: {job.get('title')}")
            
            result = self._submit_single_application(job)
            
            if result['success']:
                successful.append(job)
                self.db.save_application(job['id'], result.get('cover_letter', ''), result.get('form_data', {}))
            else:
                failed.append(job)
                logger.error(f"Application failed: {result.get('error')}")
            
            # Wait between applications
            time.sleep(random.uniform(30, 60))
        
        return {'successful': successful, 'failed': failed}
    
    def _submit_single_application(self, job):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, slow_mo=50)
            page = browser.new_page()
            
            try:
                page.goto(job['url'])
                page.wait_for_load_state("networkidle")
                
                # Find and click apply button
                apply_button = self._find_apply_button(page)
                if not apply_button:
                    return {'success': False, 'error': 'No apply button found'}
                
                apply_button.click()
                time.sleep(2)
                
                # Fill form fields
                form_data = self._fill_form_fields(page, job)
                
                # Generate cover letter (always for fresher roles)
                cover_letter = self._generate_cover_letter(job)
                if cover_letter:
                    self._fill_cover_letter(page, cover_letter)
                
                # Upload resume
                self._upload_resume(page)
                
                # Submit form
                submit_button = self._find_submit_button(page)
                if not submit_button:
                    return {'success': False, 'error': 'No submit button found'}
                
                submit_button.click()
                time.sleep(3)
                
                return {'success': True, 'cover_letter': cover_letter, 'form_data': form_data or {}}
                
            except Exception as e:
                return {'success': False, 'error': str(e)}
            finally:
                browser.close()
    
    def _find_apply_button(self, page):
        selectors = [
            ".btn-sm.apply-btn",
            ".apply-button",
            "button:has-text('Apply')",
            "button:has-text('Apply Now')",
            "button:has-text('Apply for Job')"
        ]
        
        for selector in selectors:
            try:
                button = page.query_selector(selector)
                if button and button.is_visible():
                    return button
            except:
                continue
        return None
    
    def _fill_form_fields(self, page, job):
        """Basic form field filling for common fields"""
        form_data = {}
        
        # Common field mappings
        field_mappings = {
            'name': self.profile.get('name', ''),
            'email': self.profile.get('email', ''),
            'phone': self.profile.get('phone', ''),
            'location': self.profile.get('location', ''),
            'experience': str(self.profile.get('experience_years', 0)),
            'notice period': self.profile.get('notice_period', 'Immediate')
        }
        
        for field_name, value in field_mappings.items():
            if not value:
                continue
                
            # Try different input types
            for selector in [f"input[name*='{field_name}' i]", f"input[placeholder*='{field_name}' i]"]:
                try:
                    element = page.query_selector(selector)
                    if element:
                        element.fill(value)
                        form_data[field_name] = value
                        break
                except:
                    continue
        
        return form_data
    
    def _generate_cover_letter(self, job):
        system_prompt = """You are a professional cover letter writer for an entry-level candidate.
        Write a compelling, specific cover letter that highlights:
        - Strong technical skills in Python, backend development, and AI/ML
        - Passion for learning and growth
        - Projects and academic background
        - Enthusiasm for the specific role and company
        
        Rules:
        - Under 200 words
        - Use the company name in the first sentence
        - Highlight 2-3 specific skills that match the job
        - Be enthusiastic but professional
        - No generic phrases
        - Return only the letter body"""
        
        user_prompt = f"""Candidate Profile:
        - Education: {self.profile.get('education_level', 'B.Tech Computer Science')}
        - Skills: {', '.join(self.profile.get('keywords_must_have', [])[:10])}
        - Candidate Level: Fresher/Entry Level with strong technical projects
        
        Job Details:
        - Title: {job.get('title')}
        - Company: {job.get('company')}
        - Description: {job.get('description_text', '')[:500]}
        
        Write a cover letter for this entry-level position focusing on technical skills and learning enthusiasm."""
        
        try:
            response = self.processor.process(system_prompt, user_prompt, structured_output=False)
            return response if response else None
        except:
            return None
    
    def _fill_cover_letter(self, page, cover_letter):
        """Fill cover letter textarea if present"""
        selectors = [
            "textarea[name*='cover' i]",
            "textarea[placeholder*='cover' i]",
            "textarea[name*='message' i]",
            "textarea"
        ]
        
        for selector in selectors:
            try:
                element = page.query_selector(selector)
                if element and element.is_visible():
                    element.fill(cover_letter)
                    return True
            except:
                continue
        return False
    
    def _upload_resume(self, page):
        """Upload resume file"""
        resume_path = "resume.pdf"  # Path to user's resume
        
        try:
            file_input = page.query_selector("input[type='file']")
            if file_input:
                file_input.set_input_files(resume_path)
                return True
        except:
            pass
        return False
    
    def _find_submit_button(self, page):
        selectors = [
            "button:has-text('Submit')",
            "button:has-text('Apply Now')",
            "button:has-text('Send Application')",
            "input[type='submit']"
        ]
        
        for selector in selectors:
            try:
                button = page.query_selector(selector)
                if button and button.is_visible():
                    return button
            except:
                continue
        return None