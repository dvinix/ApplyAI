# agents/discovery.py
from scrapers.internshala import InternshalaScraper
from scrapers.naukri import NaukriScraper
from scrapers.indeed import IndeedScraper
from scrapers.unstop import UnstopScraper
from scrapers.glassdoor import GlassdoorScraper
from scrapers.linkedin import LinkedInScraper
from core.db import DataManager
from loguru import logger
import time
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

class DiscoveryAgent:
    def __init__(self):
        self.db = DataManager()
        self.scrapers = [
            InternshalaScraper(),
            NaukriScraper(),
            IndeedScraper(),
            UnstopScraper(),
            GlassdoorScraper(),
            LinkedInScraper()
        ]
    
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((TimeoutError, ConnectionError))
    )
    def _run_scraper_with_retry(self, scraper):
        """Run a single scraper with retry logic"""
        return scraper.fetch_listings()
    
    def find_new_jobs(self):
        all_jobs = []
        errors = []
        scraper_stats = {}
        
        for scraper in self.scrapers:
            scraper_name = scraper.__class__.__name__
            try:
                logger.info(f"Running {scraper_name}")
                start_time = time.time()
                
                jobs = self._run_scraper_with_retry(scraper)
                
                elapsed = time.time() - start_time
                scraper_stats[scraper_name] = {
                    'jobs_found': len(jobs),
                    'time_taken': f"{elapsed:.2f}s",
                    'status': 'success'
                }
                
                all_jobs.extend(jobs)
                logger.info(f"{scraper_name} found {len(jobs)} jobs in {elapsed:.2f}s")
                time.sleep(2)  # Be respectful between platforms
                
            except Exception as e:
                error_msg = str(e)
                logger.error(f"Scraper {scraper_name} failed after retries: {error_msg}")
                errors.append(f"{scraper_name}: {error_msg}")
                scraper_stats[scraper_name] = {
                    'jobs_found': 0,
                    'time_taken': '0s',
                    'status': 'failed',
                    'error': error_msg[:100]  # Truncate long errors
                }
        
        new_jobs = []
        for job in all_jobs:
            if not self.db.listing_exists(job['url']):
                job_id = self.db.save_listing(job)
                new_jobs.append({**job, 'id': job_id})
        
        logger.info(f"Found {len(all_jobs)} total, {len(new_jobs)} new jobs")
        logger.info(f"Scraper stats: {scraper_stats}")
        
        return {
            'new_jobs': new_jobs, 
            'errors': errors,
            'stats': scraper_stats
        }