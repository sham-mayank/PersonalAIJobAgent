
import json
from pathlib import Path
from datetime import datetime

TRACKER_FILE = Path(__file__).parent / "job_tracker.json"


def load_tracked_jobs():
    if not TRACKER_FILE.exists():
        return []

    try:
        with open(TRACKER_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError):
        print("Could not read the job tracker file.")
        return []


def save_tracked_jobs(jobs):
    with open(TRACKER_FILE, "w", encoding="utf-8") as file:
        json.dump(jobs, file, indent=4)


def track_job(job):
    jobs = load_tracked_jobs()

    job_url = job.get("url", "").strip()

    if not job_url:
        return "Cannot save this job because its application URL is missing."

    # Prevent saving the same job twice
    for existing_job in jobs:
        if existing_job.get("url") == job_url:
            return "This job is already in your tracker."

    saved_job = {
        "title": job.get("title", "Not specified"),
        "company": job.get("company", "Not specified"),
        "location": job.get("location", "Not specified"),
        "salary": job.get("salary", "Not specified"),
        "description": job.get("description", ""),
        "url": job_url,
        "source": job.get("source", "Unknown"),
        "match_score": job.get("match_score", 0),
        "matched_skills": job.get("matched_skills", []),
        "missing_skills": job.get("missing_skills", []),
        "status": "Interested",
        "date_added": datetime.now().strftime("%Y-%m-%d")
    }

    jobs.append(saved_job)
    save_tracked_jobs(jobs)

    return "Job saved successfully!"


def get_tracked_jobs():
    return load_tracked_jobs()


def update_job_status(job_url, new_status):
    jobs = load_tracked_jobs()

    for job in jobs:
        if job.get("url") == job_url:
            job["status"] = new_status
            save_tracked_jobs(jobs)
            return True

    return False
