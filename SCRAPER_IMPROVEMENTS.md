# Scraper Improvements Documentation

## Overview
This document outlines the improvements made to fix failing job scrapers in the ApplyAI system.

## Problems Identified

### 1. **Timeout Errors**
- Naukri and Indeed scrapers were timing out waiting for selectors
- Original timeouts were too short (5-10 seconds)

### 2. **Anti-Bot Detection**
- Job sites were detecting and blocking headless browsers
- Missing browser fingerprinting and stealth techniques

### 3. **Outdated CSS Selectors**
- Job sites frequently update their HTML structure
- Single selector approach was fragile

### 4. **Performance Issues**
- Fetching individual job descriptions was slow
- Multiple page navigations caused timeouts

## Solutions Implemented

### 1. **Stealth Mode Integration**
All Playwright-based scrapers now use:
```python
from playwright_stealth import stealth_sync

browser = p.chromium.launch(
    headless=True,
    args=['--disable-blink-features=AutomationControlled']
)
context = browser.new_context(
    viewport={'width': 1920, 'height': 1080},
    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...'
)
page = context.new_page()
stealth_sync(page)
```

**Benefits:**
- Bypasses basic bot detection
- Mimics real browser behavior
- Removes automation indicators

### 2. **Multiple Selector Fallbacks**
Each scraper now tries multiple CSS selectors:
```python
selectors = [
    ".jobTuple",
    ".srp-jobtuple-wrapper",
    "article.jobTuple",
    ".cust-job-tuple"
]

for selector in selectors:
    try:
        page.wait_for_selector(selector, timeout=15000)
        job_cards = page.query_selector_all(selector)
        if job_cards:
            break
    except PlaywrightTimeout:
        continue
```

**Benefits:**
- Resilient to HTML structure changes
- Automatic fallback to working selectors
- Better error messages

### 3. **Increased Timeouts**
- Page load timeout: 10s → 30s
- Selector wait timeout: 5-10s → 15s
- Random delays between actions: 2-6 seconds

### 4. **Retry Logic with Exponential Backoff**
```python
@retry(
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((TimeoutError, ConnectionError))
)
def _run_scraper_with_retry(self, scraper):
    return scraper.fetch_listings()
```

**Benefits:**
- Automatic retry on transient failures
- Exponential backoff prevents rate limiting
- Graceful handling of network issues

### 5. **Performance Optimization**
- Disabled individual job description fetching
- Reduced page navigations
- Faster overall scraping time

### 6. **Better Error Handling & Logging**
```python
scraper_stats[scraper_name] = {
    'jobs_found': len(jobs),
    'time_taken': f"{elapsed:.2f}s",
    'status': 'success'
}
```

**Benefits:**
- Detailed statistics per scraper
- Better debugging information
- Performance monitoring

## Scraper-Specific Changes

### Naukri Scraper
- Added 4 fallback selectors
- Increased timeout to 30s
- Added stealth mode
- Disabled description fetching

### Indeed Scraper
- Added 5 fallback selectors including `data-jk` attribute
- Improved URL construction
- Added stealth mode
- Better error messages

### LinkedIn Scraper
- Added 4 fallback selectors
- Increased delays (4-6 seconds)
- URL parameter cleaning
- Improved location handling

### Glassdoor Scraper
- Added 4 fallback selectors
- Better popup handling
- Updated search URL to India-specific
- Added stealth mode

### Internshala & Unstop
- Already working well (HTTP/API based)
- No major changes needed
- Added better filtering

## Testing

### Run Individual Scraper Test
```bash
python test_scrapers.py
```

This will:
1. Test each scraper individually
2. Show sample job data
3. Display success/failure statistics
4. Provide detailed error messages

### Expected Output
```
✓ PASS | Internshala (HTTP)           | Jobs: 15
✓ PASS | Unstop (API)                 | Jobs: 20
✓ PASS | Naukri (Playwright)          | Jobs: 30
✓ PASS | Indeed (Playwright)          | Jobs: 30
✓ PASS | Glassdoor (Playwright)       | Jobs: 20
✓ PASS | LinkedIn (Playwright)        | Jobs: 20

Total: 6/6 scrapers working
Total jobs found: 135
```

## Future Improvements

### Short Term
1. **Proxy Rotation** - Add proxy support to avoid IP bans
2. **Session Management** - Maintain cookies across requests
3. **Rate Limiting** - Implement per-site rate limits

### Medium Term
1. **Captcha Solving** - Integrate captcha solving service
2. **Description Fetching** - Re-enable with better performance
3. **More Job Sites** - Add Monster, Shine, TimesJobs

### Long Term
1. **Machine Learning** - Predict selector changes
2. **Distributed Scraping** - Use multiple machines
3. **Real-time Monitoring** - Alert on scraper failures

## Maintenance

### When Scrapers Fail
1. Check if site HTML structure changed
2. Inspect page and update selectors
3. Add new selector to fallback list
4. Test with `test_scrapers.py`

### Monitoring
- Check logs for timeout patterns
- Monitor success rates per scraper
- Track job counts over time

### Updating Selectors
1. Open browser DevTools on target site
2. Inspect job card elements
3. Find stable CSS selectors
4. Add to fallback list in scraper
5. Test thoroughly

## Dependencies
- `playwright` - Browser automation
- `playwright-stealth` - Anti-detection
- `httpx` - HTTP requests
- `beautifulsoup4` - HTML parsing
- `tenacity` - Retry logic
- `loguru` - Logging

## Configuration
All scrapers respect user preferences from `preferences.json`:
- Target roles
- Locations
- Job types (Full Time, Internship, etc.)
- Work modes (Remote, Hybrid, Onsite)
- Salary ranges

## Support
For issues or questions:
1. Check logs in `logs/` directory
2. Run test script for diagnostics
3. Review error messages in console
4. Update selectors if needed
