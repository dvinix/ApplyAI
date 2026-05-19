# scrapers/naukri.py
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
import time
import random

class NaukriScraper:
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
                page.goto("https://www.naukri.com/python-developer-jobs", wait_until="domcontentloaded", timeout=30000)
                time.sleep(random.uniform(2, 4))
                
                # Try multiple possible selectors
                selectors = [".jobTuple", ".srp-jobtuple-wrapper", "article.jobTuple", ".cust-job-tuple"]
                job_cards = []
                
                for selector in selectors:
                    try:
                        page.wait_for_selector(selector, timeout=15000)
                        job_cards = page.query_selector_all(selector)
                        if job_cards:
                            break
                    except PlaywrightTimeout:
                        continue
                
                if not job_cards:
                    print("Naukri: No job cards found with any selector")
                    return jobs
                
                # Scroll to load more jobs
                for i in range(3):
                    page.evaluate(f"window.scrollTo(0, {(i + 1) * 800})")
                    time.sleep(random.uniform(1.5, 2.5))
                
                for card in job_cards[:30]:
                    try:
                        # Try multiple selector patterns for title
                        title_elem = (card.query_selector(".title") or 
                                     card.query_selector("a.title") or
                                     card.query_selector(".row1 a"))
                        
                        # Try multiple selector patterns for company
                        company_elem = (card.query_selector(".companyInfo span") or
                                       card.query_selector(".comp-name") or
                                       card.query_selector(".companyInfo a"))
                        
                        # Try multiple selector patterns for location
                        location_elem = (card.query_selector(".location") or
                                        card.query_selector(".locWdth") or
                                        card.query_selector(".loc-wrap"))
                        
                        link_elem = title_elem
                        
                        if not title_elem or not link_elem:
                            continue
                        
                        job_url = link_elem.get_attribute('href')
                        if job_url:
                            if not job_url.startswith('http'):
                                job_url = f"https://www.naukri.com{job_url}"
                        else:
                            continue
                        
                        job_data = {
                            'title': title_elem.inner_text().strip(),
                            'company': company_elem.inner_text().strip() if company_elem else 'Unknown',
                            'location': location_elem.inner_text().strip() if location_elem else 'India',
                            'url': job_url,
                            'portal': 'naukri',
                            'description_text': ''  # Skip description fetch to avoid timeouts
                        }
                        jobs.append(job_data)
                        
                    except Exception as e:
                        print(f"Error parsing Naukri card: {e}")
                        continue
                        
            except Exception as e:
                print(f"Naukri scraper error: {e}")
            finally:
                browser.close()
        
        return jobs
    
    def _fetch_description(self, page, url):
        """Fetch job description - currently disabled to improve performance"""
        return ''