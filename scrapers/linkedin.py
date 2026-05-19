# scrapers/linkedin.py
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
import time
import random

class LinkedInScraper:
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
                page.goto("https://www.linkedin.com/jobs/search/?keywords=python%20developer&location=India", 
                         wait_until="domcontentloaded", timeout=30000)
                time.sleep(random.uniform(4, 6))
                
                # Try multiple possible selectors for LinkedIn
                selectors = [
                    ".job-card-container",
                    ".jobs-search__results-list li",
                    ".scaffold-layout__list-container li",
                    "div[data-job-id]"
                ]
                job_cards = []
                
                for selector in selectors:
                    try:
                        page.wait_for_selector(selector, timeout=15000)
                        job_cards = page.query_selector_all(selector)
                        if job_cards:
                            print(f"LinkedIn: Found {len(job_cards)} jobs with selector: {selector}")
                            break
                    except PlaywrightTimeout:
                        continue
                
                if not job_cards:
                    print("LinkedIn: No job cards found with any selector")
                    return jobs
                
                # Scroll slowly to load more jobs
                for i in range(3):
                    page.evaluate(f"window.scrollTo(0, {(i + 1) * 600})")
                    time.sleep(random.uniform(2, 3))
                
                for card in job_cards[:20]:
                    try:
                        # Try multiple selector patterns for title
                        title_elem = (card.query_selector(".job-card-list__title") or
                                     card.query_selector(".base-search-card__title") or
                                     card.query_selector("h3.base-search-card__title") or
                                     card.query_selector(".job-card-container__link"))
                        
                        # Try multiple selector patterns for company
                        company_elem = (card.query_selector(".job-card-container__company-name") or
                                       card.query_selector(".base-search-card__subtitle") or
                                       card.query_selector("h4.base-search-card__subtitle"))
                        
                        # Try multiple selector patterns for location
                        location_elem = (card.query_selector(".job-card-container__metadata-item") or
                                        card.query_selector(".job-search-card__location") or
                                        card.query_selector(".base-search-card__metadata"))
                        
                        # Try multiple selector patterns for link
                        link_elem = (card.query_selector("a") or
                                    card.query_selector(".base-card__full-link"))
                        
                        if not title_elem or not link_elem:
                            continue
                        
                        job_url = link_elem.get_attribute('href')
                        if job_url:
                            # Clean up LinkedIn tracking parameters
                            if '?' in job_url:
                                job_url = job_url.split('?')[0]
                            if not job_url.startswith('http'):
                                job_url = f"https://www.linkedin.com{job_url}"
                        else:
                            continue
                        
                        job_data = {
                            'title': title_elem.inner_text().strip(),
                            'company': company_elem.inner_text().strip() if company_elem else 'Unknown',
                            'location': location_elem.inner_text().strip() if location_elem else 'Remote',
                            'url': job_url,
                            'portal': 'linkedin',
                            'description_text': '',
                            'apply_type': 'manual'
                        }
                        
                        jobs.append(job_data)
                        
                    except Exception as e:
                        print(f"Error parsing LinkedIn card: {e}")
                        continue
                        
            except Exception as e:
                print(f"LinkedIn scraper error: {e}")
            finally:
                browser.close()
        
        return jobs
    
    def _fetch_description(self, page, url):
        """Fetch job description - currently disabled to improve performance"""
        return ''