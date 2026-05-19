# scrapers/indeed.py
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
import time
import random

class IndeedScraper:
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
                page.goto("https://in.indeed.com/jobs?q=python+developer&l=bangalore", wait_until="domcontentloaded", timeout=30000)
                time.sleep(random.uniform(3, 5))
                
                # Try multiple possible selectors for Indeed
                selectors = [
                    ".job_seen_beacon",
                    "div[data-jk]",
                    ".jobsearch-ResultsList > li",
                    ".slider_container .job_seen_beacon",
                    "div.cardOutline"
                ]
                job_cards = []
                
                for selector in selectors:
                    try:
                        page.wait_for_selector(selector, timeout=15000)
                        job_cards = page.query_selector_all(selector)
                        if job_cards:
                            print(f"Indeed: Found {len(job_cards)} jobs with selector: {selector}")
                            break
                    except PlaywrightTimeout:
                        continue
                
                if not job_cards:
                    print("Indeed: No job cards found with any selector")
                    return jobs
                
                for card in job_cards[:30]:
                    try:
                        # Try multiple selector patterns for title
                        title_elem = (card.query_selector(".jobTitle span") or
                                     card.query_selector("h2.jobTitle") or
                                     card.query_selector("a[data-jk] span") or
                                     card.query_selector(".jcs-JobTitle span"))
                        
                        # Try multiple selector patterns for company
                        company_elem = (card.query_selector(".companyName") or
                                       card.query_selector("[data-testid='company-name']") or
                                       card.query_selector(".company"))
                        
                        # Try multiple selector patterns for location
                        location_elem = (card.query_selector(".companyLocation") or
                                        card.query_selector("[data-testid='text-location']") or
                                        card.query_selector(".location"))
                        
                        # Try multiple selector patterns for link
                        link_elem = (card.query_selector(".jcs-JobTitle") or
                                    card.query_selector("h2.jobTitle a") or
                                    card.query_selector("a[data-jk]"))
                        
                        if not title_elem or not link_elem:
                            continue
                        
                        job_url = link_elem.get_attribute('href')
                        if job_url:
                            if not job_url.startswith('http'):
                                job_url = f"https://in.indeed.com{job_url}"
                        else:
                            # Try to get data-jk attribute for URL construction
                            job_id = card.get_attribute('data-jk')
                            if job_id:
                                job_url = f"https://in.indeed.com/viewjob?jk={job_id}"
                            else:
                                continue
                        
                        job_data = {
                            'title': title_elem.inner_text().strip(),
                            'company': company_elem.inner_text().strip() if company_elem else 'Unknown',
                            'location': location_elem.inner_text().strip() if location_elem else 'Remote',
                            'url': job_url,
                            'portal': 'indeed',
                            'description_text': ''  # Skip description fetch to improve performance
                        }
                        jobs.append(job_data)
                        
                    except Exception as e:
                        print(f"Error parsing Indeed card: {e}")
                        continue
                        
            except Exception as e:
                print(f"Indeed scraper error: {e}")
            finally:
                browser.close()
        
        return jobs
    
    def _fetch_description(self, page, url):
        """Fetch job description - currently disabled to improve performance"""
        return ''