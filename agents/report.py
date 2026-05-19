"""Compile and optionally email a daily pipeline report."""

from datetime import datetime
from loguru import logger
from core.db import DataManager


class ReportAgent:
	def __init__(self):
		self.db = DataManager()

	def compile_report(self, state):
		"""Build a simple summary dictionary and persist it."""
		scraped = state.get("scraped_jobs", [])
		scored = state.get("scored_jobs", [])
		applied = state.get("applied_jobs", [])
		failed = state.get("failed_jobs", [])
		manual_review = state.get("manual_review_jobs", [])

		top_job = None
		if scored:
			top_job = max(scored, key=lambda job: job.get("match_score", 0))

		report_data = {
			"report_date": datetime.now(),
			"total_found": len(scraped),
			"new_listings": len(scraped),
			"scored_count": len(scored),
			"submitted_count": len(applied),
			"skipped_count": len(manual_review),
			"failed_count": len(failed),
			"top_job_title": (top_job or {}).get("title"),
			"top_job_company": (top_job or {}).get("company"),
			"top_match_score": (top_job or {}).get("match_score", 0),
		}

		try:
			self.db.save_daily_summary(report_data)
		except Exception as exc:
			logger.error(f"Failed to save daily report: {exc}")

		return report_data

	def send_email(self, report_data):
		"""Placeholder for email delivery."""
		logger.info(
			"Daily report: found={found}, scored={scored}, applied={applied}, failed={failed}".format(
				found=report_data.get("total_found", 0),
				scored=report_data.get("scored_count", 0),
				applied=report_data.get("submitted_count", 0),
				failed=report_data.get("failed_count", 0),
			)
		)
