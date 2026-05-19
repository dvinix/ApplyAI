# core/profile.py
import json
import os

class UserProfile:
    def __init__(self):
        self.profile_data = self._load_profile()
        self.preferences = self._load_preferences()
    
    def _load_profile(self):
        if os.path.exists("profile.json"):
            with open("profile.json", "r") as f:
                return json.load(f)
        return self._get_default_profile()
    
    def _load_preferences(self):
        if os.path.exists("preferences.json"):
            with open("preferences.json", "r") as f:
                return json.load(f)
        return {}
    
    def _get_default_profile(self):
        return {
            "name": "",
            "email": "",
            "phone": "",
            "location": "",
            "skills": [],
            "experience_years": 0,
            "current_role": "",
            "education": "",
            "expected_salary": 0,
            "notice_period": "Immediate",
            "professional_summary": ""
        }
    
    def get_combined_profile(self):
        """Merge profile and preferences for use in prompts"""
        combined = {**self.profile_data, **self.preferences}
        return combined
    
    def get_formatted_text(self):
        """Format profile as readable text for LLM prompts"""
        profile = self.get_combined_profile()
        text = f"""
        Candidate Information:
        - Current Role: {profile.get('current_role', 'Fresher/Entry Level')}
        - Experience Level: {profile.get('candidate_level', 'Fresher')} ({profile.get('experience_years', 0)} years)
        - Education: {profile.get('education_level', 'B.Tech Computer Science')}
        - Notice Period: {profile.get('notice_period', 'Immediate')}
        - Open to Relocation: {profile.get('open_to_relocation', True)}
        
        Target Preferences:
        - Target Roles: {', '.join(profile.get('target_roles', []))}
        - Preferred Locations: {', '.join(profile.get('locations', []))}
        - Job Types: {', '.join(profile.get('job_type', []))}
        - Work Modes: {', '.join(profile.get('work_mode', []))}
        - Preferred Industries: {', '.join(profile.get('preferred_industries', []))}
        
        Technical Skills:
        - Required Skills: {', '.join(profile.get('keywords_must_have', []))}
        - Additional Skills: {', '.join(profile.get('keywords_good_to_have', []))}
        
        Must Avoid in Job Descriptions:
        - {', '.join(profile.get('keywords_avoid', []))}
        
        Professional Summary: {profile.get('professional_summary', 'Entry-level professional passionate about software development and AI technologies.')}
        """
        return text

profile_manager = UserProfile()

def get_profile():
    return profile_manager.get_combined_profile()

def get_profile_text():
    return profile_manager.get_formatted_text()