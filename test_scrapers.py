# test_scrapers.py
"""
Test script to verify individual scrapers are working
"""
from scrapers.internshala import InternshalaScraper
from scrapers.naukri import NaukriScraper
from scrapers.indeed import IndeedScraper
from scrapers.unstop import UnstopScraper
from scrapers.glassdoor import GlassdoorScraper
from scrapers.linkedin import LinkedInScraper
from loguru import logger
import sys

def test_scraper(scraper_class, name):
    """Test a single scraper"""
    logger.info(f"\n{'='*60}")
    logger.info(f"Testing {name}")
    logger.info(f"{'='*60}")
    
    try:
        scraper = scraper_class()
        jobs = scraper.fetch_listings()
        
        logger.success(f"✓ {name} SUCCESS: Found {len(jobs)} jobs")
        
        if jobs:
            # Show first job as sample
            sample = jobs[0]
            logger.info(f"Sample job:")
            logger.info(f"  Title: {sample.get('title', 'N/A')}")
            logger.info(f"  Company: {sample.get('company', 'N/A')}")
            logger.info(f"  Location: {sample.get('location', 'N/A')}")
            logger.info(f"  URL: {sample.get('url', 'N/A')[:80]}...")
        
        return True, len(jobs)
        
    except Exception as e:
        logger.error(f"✗ {name} FAILED: {str(e)}")
        return False, 0

def main():
    """Test all scrapers"""
    logger.info("Starting scraper tests...")
    logger.info("This may take several minutes...\n")
    
    scrapers = [
        (InternshalaScraper, "Internshala (HTTP)"),
        (UnstopScraper, "Unstop (API)"),
        (NaukriScraper, "Naukri (Playwright)"),
        (IndeedScraper, "Indeed (Playwright)"),
        (GlassdoorScraper, "Glassdoor (Playwright)"),
        (LinkedInScraper, "LinkedIn (Playwright)")
    ]
    
    results = {}
    total_jobs = 0
    
    for scraper_class, name in scrapers:
        success, job_count = test_scraper(scraper_class, name)
        results[name] = {'success': success, 'jobs': job_count}
        total_jobs += job_count
    
    # Summary
    logger.info(f"\n{'='*60}")
    logger.info("SUMMARY")
    logger.info(f"{'='*60}")
    
    successful = sum(1 for r in results.values() if r['success'])
    failed = len(results) - successful
    
    for name, result in results.items():
        status = "✓ PASS" if result['success'] else "✗ FAIL"
        logger.info(f"{status} | {name:30} | Jobs: {result['jobs']}")
    
    logger.info(f"\nTotal: {successful}/{len(results)} scrapers working")
    logger.info(f"Total jobs found: {total_jobs}")
    
    if failed > 0:
        logger.warning(f"\n{failed} scraper(s) failed. Check logs above for details.")
        sys.exit(1)
    else:
        logger.success("\n✓ All scrapers working!")
        sys.exit(0)

if __name__ == "__main__":
    main()
