# scrapers/unstop.py
import httpx
from core.profile import get_profile

class UnstopScraper:
    def __init__(self):
        self.preferences = get_profile()
    
    def fetch_listings(self):
        jobs = []
        api_url = "https://unstop.com/api/public/opportunity/search"
        
        # Search for different opportunity types based on preferences
        opportunity_types = ['job']
        if 'Internship' in self.preferences.get('job_type', []):
            opportunity_types.append('internship')
        
        for opp_type in opportunity_types:
            payload = {
                "opportunity_type": opp_type,
                "search": "python developer",
                "page": 1,
                "filters": {
                    "location": self.preferences.get('locations', [])[:3],
                    "work_mode": self.preferences.get('work_mode', [])
                }
            }
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Content-Type': 'application/json'
            }
            
            with httpx.Client(headers=headers, timeout=30.0) as client:
                try:
                    response = client.post(api_url, json=payload)
                    if response.status_code == 200:
                        data = response.json()
                        opportunities = data.get('data', {}).get('data', [])
                        
                        for opp in opportunities[:20]:
                            # Extract work mode from opportunity data
                            work_mode = self._extract_work_mode(opp)
                            
                            job_data = {
                                'title': opp.get('title', 'Unknown'),
                                'company': opp.get('organisation', {}).get('name', 'Unknown'),
                                'location': opp.get('location', 'Remote'),
                                'url': f"https://unstop.com/opportunities/{opp.get('slug', '')}",
                                'portal': 'unstop',
                                'description_text': opp.get('description', ''),
                                'salary': opp.get('stipend', opp.get('salary', 'Not specified')),
                                'job_type': opp_type.capitalize(),
                                'work_mode': work_mode
                            }
                            
                            # Filter by preferred work mode
                            if work_mode in self.preferences.get('work_mode', []):
                                jobs.append(job_data)
                                
                except Exception as e:
                    print(f"Error fetching from Unstop: {e}")
                    continue
        
        return jobs
    
    def _extract_work_mode(self, opportunity):
        """Extract work mode from opportunity data"""
        mode = opportunity.get('work_mode', '')
        if 'remote' in mode.lower():
            return 'Remote'
        elif 'hybrid' in mode.lower():
            return 'Hybrid'
        else:
            return 'Onsite'