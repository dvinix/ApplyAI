# scrapers/glassdoor.py
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
import time
import random

class GlassdoorScraper:
    def _apply_stealth(self, page):
        """Apply stealth techniques to avoid bot detection"""
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            window.chrome = { runtime: {} };
        """)
    
    def fetch_listings(self):
        jobs = []
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox'
                ]
            )
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = context.new_page()
            self._apply_stealth(page)
            
            try:
                page.goto("https://www.glassdoor.com/Job/india-python-developer-jobs-SRCH_IL.0,5_IN115_KO6,22.htm", 
                         wait_until="domcontentloaded", timeout=30000)
                time.sleep(random.uniform(4, 6))
                
                # Close any popups
                try:
                    page.keyboard.press("Escape")
                    time.sleep(1)
                except:
                    pass
                
                # Try multiple possible selectors for Glassdoor
                selectors = [
                    ".JobCard",
                    "li[data-test='jobListing']",
                    ".react-job-listing",
                    "article.JobCard"
                ]
                job_cards = []
                
                for selector in selectors:
                    try:
                        page.wait_for_selector(selector, timeout=15000)
                        job_cards = page.query_selector_all(selector)
                        if job_cards:
                            print(f"Glassdoor: Found {len(job_cards)} jobs with selector: {selector}")
                            break
                    except PlaywrightTimeout:
                        continue
                
                if not job_cards:
                    print("Glassdoor: No job cards found with any selector")
                    return jobs
                
                for card in job_cards[:20]:
                    try:
                        # Try multiple selector patterns for title
                        title_elem = (card.query_selector(".JobCard_jobTitle__GLyJj") or
                                     card.query_selector("[data-test='job-title']") or
                                     card.query_selector("a.jobLink") or
                                     card.query_selector(".job-title"))
                        
                        # Try multiple selector patterns for company
                        company_elem = (card.query_selector(".EmployerProfile_compactEmployerName__9MGcV") or
                                       card.query_selector("[data-test='employer-name']") or
                                       card.query_selector(".employer-name"))
                        
                        # Try multiple selector patterns for location
                        location_elem = (card.query_selector(".JobCard_location__rCz3x") or
                                        card.query_selector("[data-test='emp-location']") or
                                        card.query_selector(".location"))
                        
                        # Try multiple selector patterns for link
                        link_elem = (card.query_selector("a") or
                                    card.query_selector("[data-test='job-link']"))
                        
                        if not title_elem or not link_elem:
                            continue
                        
                        job_url = link_elem.get_attribute('href')
                        if job_url:
                            if not job_url.startswith('http'):
                                job_url = f"https://www.glassdoor.com{job_url}"
                        else:
                            continue
                        
                        job_data = {
                            'title': title_elem.inner_text().strip(),
                            'company': company_elem.inner_text().strip() if company_elem else 'Unknown',
                            'location': location_elem.inner_text().strip() if location_elem else 'Remote',
                            'url': job_url,
                            'portal': 'glassdoor',
                            'description_text': '',
                            'apply_type': 'manual'
                        }
                        jobs.append(job_data)
                        
                    except Exception as e:
                        print(f"Error parsing Glassdoor card: {e}")
                        continue
                        
            except Exception as e:
                print(f"Glassdoor scraper error: {e}")
            finally:
                browser.close()
        
        return jobs
    
    def _fetch_description(self, page, url):
        """Fetch job description - currently disabled to improve performance"""
        return ''