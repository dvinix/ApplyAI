# scrapers/internshala.py
import httpx
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin
from core.profile import get_profile

class InternshalaScraper:
    def __init__(self):
        self.base_url = "https://internshala.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.preferences = get_profile()
    
    def fetch_listings(self):
        jobs = []
        search_terms = ["python", "backend", "android", "machine-learning", "ai", "software-developer"]
        
        for term in search_terms:
            search_url = f"{self.base_url}/jobs/keyword-{term}/"
            
            with httpx.Client(headers=self.headers, timeout=30.0) as client:
                try:
                    response = client.get(search_url)
                    if response.status_code != 200:
                        continue
                    
                    soup = BeautifulSoup(response.text, 'html.parser')
                    job_cards = soup.find_all('div', class_='internship_meta')
                    
                    for card in job_cards[:15]:  # Limit per search term
                        try:
                            title_elem = card.find('div', class_='profile')
                            company_elem = card.find('div', class_='company_name')
                            location_elem = card.find('div', class_='location_link')
                            link_elem = card.find('a', class_='view_detail_button')
                            job_type_elem = card.find('div', class_='internship_type')
                            
                            if not all([title_elem, link_elem]):
                                continue
                            
                            # Determine job type
                            job_type_text = job_type_elem.text.strip() if job_type_elem else "Full Time"
                            job_type = self._determine_job_type(job_type_text)
                            
                            # Skip if job type not preferred
                            if job_type not in self.preferences.get('job_type', []):
                                continue
                            
                            job_url = urljoin(self.base_url, link_elem.get('href', ''))
                            job_data = {
                                'title': title_elem.text.strip(),
                                'company': company_elem.text.strip() if company_elem else 'Unknown',
                                'location': location_elem.text.strip() if location_elem else 'Remote',
                                'url': job_url,
                                'portal': 'internshala',
                                'salary': self._extract_salary(card),
                                'job_type': job_type,
                                'work_mode': self._determine_work_mode(card)
                            }
                            
                            # Fetch full description
                            job_data['description_text'] = self._fetch_description(job_url, client)
                            jobs.append(job_data)
                            time.sleep(0.5)
                            
                        except Exception as e:
                            print(f"Error parsing job card: {e}")
                            continue
                            
                except Exception as e:
                    print(f"Error fetching from Internshala: {e}")
                    continue
        
        return jobs
    
    def _determine_job_type(self, text):
        text_lower = text.lower()
        if 'intern' in text_lower:
            return 'Internship'
        elif 'trainee' in text_lower:
            return 'Trainee'
        elif 'full time' in text_lower:
            return 'Full Time'
        else:
            return 'Entry Level'
    
    def _determine_work_mode(self, card):
        location_text = card.find('div', class_='location_link')
        if location_text and 'remote' in location_text.text.lower():
            return 'Remote'
        elif 'hybrid' in location_text.text.lower() if location_text else False:
            return 'Hybrid'
        else:
            return 'Onsite'
    
    def _extract_salary(self, card):
        stipend_elem = card.find('div', class_='stipend')
        return stipend_elem.text.strip() if stipend_elem else 'Not specified'
    
    def _fetch_description(self, url, client):
        try:
            response = client.get(url)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                desc_elem = soup.find('div', class_='job-description')
                return desc_elem.text.strip() if desc_elem else ''
        except:
            pass
        return ''