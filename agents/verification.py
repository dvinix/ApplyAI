"""Lightweight verification step for submitted applications."""

from loguru import logger
from core.db import DataManager


class VerificationAgent:
	def __init__(self):
		self.db = DataManager()

	def check_submissions(self, jobs):
		"""Mark submissions for manual verification and persist status."""
		if not jobs:
			return []

		verified_jobs = []
		for job in jobs:
			job_id = job.get("id")
			if job_id is None:
				logger.warning("Verification skipped: missing job id")
				verified_jobs.append(job)
				continue

			try:
				session = self.db.Session()
				record = session.query(self.db.ApplicationRecord).filter_by(job_id=job_id).first()
				if record:
					record.verification_result = "pending_verification"
					session.commit()
				session.close()
			except Exception as exc:
				logger.error(f"Verification update failed for job {job_id}: {exc}")

			job["verification_result"] = "pending_verification"
			verified_jobs.append(job)

		return verified_jobs
