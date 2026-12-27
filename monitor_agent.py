"""Integration point for an existing job detector.

The repository had no monitoring implementation to preserve or attach to. Call
notify_new_jobs() only with jobs returned by the detector's new-job comparison.
Each job dictionary uses the existing email module's title/company/salary/
location/link keys, plus optional qualification/description/deadline keys.
"""
from email_notification import send_job_email


def notify_new_jobs(new_jobs):
    """Send alerts for jobs already identified as genuinely new by the caller.

    The SQLite notification ledger makes repeated calls and process restarts
    idempotent for each job/recipient pair.
    """
    results = []
    for job in new_jobs:
        results.append(send_job_email(job))
    return results


if __name__ == "__main__":
    print("No job detector is present in this project. Connect notify_new_jobs() to the existing detector's new-job results.")
