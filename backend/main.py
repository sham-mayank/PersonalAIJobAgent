
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from job_tools import (
    search_remote_jobs,
    match_jobs,
    match_email_jobs,
    fetch_job_description,
    rank_email_jobs_with_ai
)

from job_tracker import (
    track_job,
    get_tracked_jobs,
    update_job_status
)

from gmail_reader import authenticate_gmail
from job_email_parser import get_job_alerts

from agent import agent


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="CareerPilot API",
    description="Backend API for Personal AI Job Search Agent",
    version="1.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
PROFILE_FILE = BASE_DIR / "career_profile.json"


def load_profile():

    if not PROFILE_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="career_profile.json not found."
        )

    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    except (OSError, ValueError) as error:
        raise HTTPException(
            status_code=500,
            detail=f"Could not load career profile: {error}"
        )


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class SaveJobRequest(BaseModel):
    job: dict


class UpdateStatusRequest(BaseModel):
    job_url: str
    new_status: str


class AssistantChatRequest(BaseModel):
    message: str


# --------------------------------------------------
# GMAIL JOB SEARCH SERVICE
# --------------------------------------------------

def fetch_gmail_jobs_data(max_results=10):

    profile = load_profile()

    service = authenticate_gmail()

    jobs = get_job_alerts(
        service,
        max_results=max_results
    )

    enriched_jobs = []

    for job in jobs:
        job = fetch_job_description(job)
        enriched_jobs.append(job)

    matched_jobs = match_email_jobs(
        enriched_jobs,
        profile
    )

    return matched_jobs


# --------------------------------------------------
# AI ASSISTANT - GMAIL COMMAND DETECTION
# --------------------------------------------------

def is_gmail_job_search_request(message):

    message = message.lower()

    gmail_keywords = [
        "gmail",
        "email alerts",
        "job alert emails",
        "mailbox"
    ]

    action_keywords = [
        "fetch",
        "find",
        "search",
        "check",
        "get",
        "look",
        "retrieve",
        "show"
    ]

    has_gmail_keyword = any(
        keyword in message
        for keyword in gmail_keywords
    )

    has_action_keyword = any(
        keyword in message
        for keyword in action_keywords
    )

    return has_gmail_keyword and has_action_keyword


def format_gmail_jobs_for_assistant(jobs):

    if not jobs:
        return (
            "I checked your Gmail job alerts, but I couldn't "
            "find any jobs matching the current search."
        )

    lines = [
        f"I fetched {len(jobs)} jobs from your Gmail job alerts.",
        "",
        "Here are the results:"
    ]

    for index, job in enumerate(jobs, start=1):

        title = job.get("title", "Title unavailable")
        company = job.get("company", "Company unavailable")
        location = job.get("location", "Location unavailable")
        score = job.get("match_score", "Not available")
        url = job.get("url", "")

        lines.extend([
            "",
            f"{index}. {title}",
            f"Company: {company}",
            f"Location: {location}",
            f"Match score: {score}",
        ])

        if url:
            lines.append(f"Apply link: {url}")

    lines.extend([
        "",
        "These jobs have been fetched and matched against your career profile.",
        "They have not been applied to or automatically saved.",
        "Tell me if you want to review or save any of these jobs."
    ])

    return "\n".join(lines)


# --------------------------------------------------
# BASIC API ROUTES
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to CareerPilot API",
        "status": "Running"
    }


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "application": "CareerPilot"
    }


# --------------------------------------------------
# AI ASSISTANT
# --------------------------------------------------

@app.post("/api/assistant/chat")
def assistant_chat(request: AssistantChatRequest):

    user_message = request.message.strip()

    if not user_message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    try:

        # Check whether the user wants Gmail job search
        if is_gmail_job_search_request(user_message):

            jobs = fetch_gmail_jobs_data(max_results=10)

            ai_response = format_gmail_jobs_for_assistant(jobs)

            # Preserve the action and results in conversation history
            agent.messages.append({
                "role": "user",
                "content": user_message
            })

            agent.messages.append({
                "role": "assistant",
                "content": ai_response
            })

            return {
                "user_message": user_message,
                "response": ai_response,
                "action": "gmail_job_search",
                "total": len(jobs),
                "jobs": jobs
            }

        # Normal AI conversation
        ai_response = agent.chat(user_message)

        return {
            "user_message": user_message,
            "response": ai_response,
            "action": "chat"
        }

    except Exception as error:

        # Remove a failed user message from conversation history
        if (
            agent.messages
            and agent.messages[-1]["role"] == "user"
        ):
            agent.messages.pop()

        raise HTTPException(
            status_code=503,
            detail=(
                "CareerPilot could not complete your request. "
                "Check whether Ollama and Gmail authentication "
                "are working. "
                f"Technical details: {error}"
            )
        )


@app.post("/api/assistant/reset")
def reset_assistant():

    agent.messages = agent.messages[:1]

    return {
        "message": "AI assistant conversation has been reset."
    }


# --------------------------------------------------
# REMOTIVE JOB SEARCH
# --------------------------------------------------

@app.get("/api/jobs/remotive")
def search_remotive(
    keyword: str = Query(default="SAP BTP", min_length=1),
    limit: int = Query(default=10, ge=1, le=50)
):

    profile = load_profile()

    jobs = search_remote_jobs(
        keyword=keyword,
        limit=limit
    )

    matched_jobs = match_jobs(
        jobs,
        profile
    )

    return {
        "source": "Remotive",
        "keyword": keyword,
        "total": len(matched_jobs),
        "jobs": matched_jobs
    }


# --------------------------------------------------
# GMAIL JOB ALERT SEARCH
# --------------------------------------------------

@app.get("/api/jobs/gmail")
def search_gmail_jobs(
    max_results: int = Query(default=10, ge=1, le=50)
):

    try:

        matched_jobs = fetch_gmail_jobs_data(
            max_results=max_results
        )

        return {
            "source": "Gmail Job Alerts",
            "total": len(matched_jobs),
            "jobs": matched_jobs
        }

    except HTTPException:
        raise

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Gmail job search failed: {error}"
        )


# --------------------------------------------------
# SAVED JOBS
# --------------------------------------------------

@app.get("/api/jobs/saved")
def saved_jobs():

    jobs = get_tracked_jobs()

    return {
        "total": len(jobs),
        "jobs": jobs
    }


# --------------------------------------------------
# SAVE A JOB
# --------------------------------------------------

@app.post("/api/jobs/save")
def save_job(request: SaveJobRequest):

    result = track_job(request.job)

    return {
        "message": result
    }


# --------------------------------------------------
# UPDATE APPLICATION STATUS
# --------------------------------------------------

@app.patch("/api/jobs/status")
def change_job_status(request: UpdateStatusRequest):

    allowed_statuses = [
        "Interested",
        "Applied",
        "Interview",
        "Rejected",
        "Offer"
    ]

    if request.new_status not in allowed_statuses:

        raise HTTPException(
            status_code=400,
            detail="Invalid application status."
        )

    updated = update_job_status(
        request.job_url,
        request.new_status
    )

    if not updated:

        raise HTTPException(
            status_code=404,
            detail="Job not found in tracker."
        )

    return {
        "message": "Application status updated successfully!",
        "status": request.new_status
    }
