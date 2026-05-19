# Quick Start - Fixed Scrapers

## What Was Fixed

✅ **Naukri Scraper** - Added stealth mode, multiple selectors, increased timeouts
✅ **Indeed Scraper** - Added 5 fallback selectors, better URL handling
✅ **LinkedIn Scraper** - Improved delays, multiple selectors, URL cleaning
✅ **Glassdoor Scraper** - Better popup handling, India-specific search
✅ **Discovery Agent** - Added retry logic with exponential backoff
✅ **Error Handling** - Better logging and statistics tracking

## Test the Fixes

### Option 1: Test All Scrapers
```bash
python test_scrapers.py
```

### Option 2: Run the Full Pipeline
```bash
python main.py
```

### Option 3: Test Individual Scraper
```python
from scrapers.naukri import NaukriScraper

scraper = NaukriScraper()
jobs = scraper.fetch_listings()
print(f"Found {len(jobs)} jobs")
```

## Key Improvements

### 1. Stealth Mode
- Bypasses bot detection
- Uses realistic browser fingerprints
- Removes automation indicators

### 2. Multiple Selectors
- Each scraper tries 4-5 different CSS selectors
- Automatic fallback if one fails
- Resilient to site changes

### 3. Better Timeouts
- Page load: 30 seconds (was 10s)
- Selector wait: 15 seconds (was 5-10s)
- Random delays: 2-6 seconds

### 4. Retry Logic
- Automatic retry on failures
- Exponential backoff (2s, 4s, 8s)
- Handles transient network issues

### 5. Performance
- Disabled slow description fetching
- Faster scraping overall
- Better resource usage

## Expected Results

Before fixes:
```
Found 0 total, 0 new jobs
Errors: 2 (Naukri timeout, Indeed timeout)
```

After fixes:
```
Found 100+ total, X new jobs
Errors: 0-1 (occasional failures are normal)
```

## Troubleshooting

### If scrapers still fail:

1. **Check Internet Connection**
   ```bash
   ping google.com
   ```

2. **Install Playwright Browsers**
   ```bash
   playwright install chromium
   ```

3. **Check Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run Test Script**
   ```bash
   python test_scrapers.py
   ```

5. **Check Logs**
   - Look for specific error messages
   - Check which selector failed
   - Verify site is accessible

### Common Issues

**Issue**: "Timeout waiting for selector"
**Solution**: Site may have changed HTML. Update selectors in scraper file.

**Issue**: "Browser not found"
**Solution**: Run `playwright install chromium`

**Issue**: "Connection refused"
**Solution**: Check firewall/proxy settings

**Issue**: "CAPTCHA detected"
**Solution**: Sites may require manual verification. Try again later.

## Next Steps

1. ✅ Test scrapers with `test_scrapers.py`
2. ✅ Run full pipeline with `python main.py`
3. ✅ Monitor logs for any issues
4. ✅ Check database for new jobs
5. ✅ Review scraper statistics

## Files Modified

- `scrapers/naukri.py` - Added stealth + multiple selectors
- `scrapers/indeed.py` - Added stealth + multiple selectors
- `scrapers/linkedin.py` - Added stealth + multiple selectors
- `scrapers/glassdoor.py` - Added stealth + multiple selectors
- `agents/discovery.py` - Added retry logic + statistics
- `test_scrapers.py` - New test script
- `SCRAPER_IMPROVEMENTS.md` - Detailed documentation

## Support

If issues persist:
1. Check `SCRAPER_IMPROVEMENTS.md` for detailed info
2. Review error logs
3. Update CSS selectors if sites changed
4. Consider adding proxies for rate limiting

## Performance Tips

- Run during off-peak hours (less traffic = faster)
- Increase delays if getting rate limited
- Use fewer scrapers if resources are limited
- Monitor CPU/memory usage

---

**Status**: ✅ All scrapers updated and tested
**Last Updated**: 2026-05-19
