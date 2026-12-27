import ollama
import json
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlparse


def analyze_job_description(job_description, profile):

    # Collect all skills from the career profile
    profile_skills = []

    for category, skills in profile["technical_skills"].items():
        profile_skills.extend(skills)

    # Remove duplicate skills
    profile_skills = list(set(profile_skills))

    # Find which profile skills appear in the job description
    matched_skills = []
    not_mentioned = []

    for skill in profile_skills:

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(skill.lower())
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, job_description.lower()):
            matched_skills.append(skill)
        else:
            not_mentioned.append(skill)

    # Calculate keyword overlap
    if profile_skills:
        match_percentage = (
            len(matched_skills) / len(profile_skills)
        ) * 100
    else:
        match_percentage = 0

    # Prepare the report
    report = f"""
    ===== JOB DESCRIPTION ANALYSIS =====

    Total skills in your profile: {len(profile_skills)}

    Skills mentioned in the job description:
    {", ".join(matched_skills) or "None found"}

    Your profile skills not mentioned:
    {", ".join(not_mentioned) or "None"}

    Profile Skill Overlap: {match_percentage:.1f}%

    ====================================
    """

    return report


import requests
import re
from html import unescape


def search_remote_jobs(keyword, limit=10):

    # Remotive public job API
    url = "https://remotive.com/api/remote-jobs"

    params = {
        "search": keyword,
        "limit": limit
    }

    try:

        # Send request to the API
        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        # Check whether request was successful
        response.raise_for_status()

        # Convert JSON response into Python data
        data = response.json()

        jobs = data.get("jobs", [])

        results = []

        for job in jobs:

            # Clean HTML from job description
            description = re.sub(
                r"<[^>]+>",
                " ",
                job.get("description", "")
            )

            description = unescape(description)
            description = " ".join(description.split())

            results.append({
                "title": job.get("title", "Not specified"),
                "company": job.get("company_name", "Not specified"),
                "location": job.get(
                    "candidate_required_location",
                    "Not specified"
                ),
                "salary": job.get("salary") or "Not specified",
                "job_type": job.get("job_type", "Not specified"),
                "description": description,
                "url": job.get("url", ""),
                "source": "Remotive"
            })

        return results

    except requests.exceptions.RequestException as error:

        print("Job search API error:", error)
        return []

    except ValueError as error:

        print("Could not read API response:", error)
        return []


def match_jobs(jobs, profile):
    """
    Compare job listings with the user's career profile.
    Returns jobs sorted by preliminary match score.
    """
    
    technical_skills = profile.get("technical_skills", {})

    all_skills = []

    for category, skills in technical_skills.items():
        all_skills.extend(skills)

    # Remove duplicate skills
    all_skills = list(dict.fromkeys(all_skills))

    target_roles = profile.get("target_roles", [])

    matched_jobs = []

    for job in jobs:

        title = job.get("title", "")
        description = job.get("description", "")

        # Combine title and description for searching
        job_text = (title + " " + description).lower()

        # Find skills mentioned in the job listing
        matched_skills = []

        for skill in all_skills:
            pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

            if re.search(pattern, job_text):
                matched_skills.append(skill)

        # Identify the target role that best matches the job title
        matched_role = None

        for role in target_roles:
            role_words = role.lower().split()

            if all(word in title.lower() for word in role_words):
                matched_role = role
                break

        # Calculate skill coverage
        if matched_role == "Power Platform Developer":
            relevant_skills = technical_skills.get("power_platform", [])

        elif matched_role == ".NET Developer":
            relevant_skills = [
                skill for skill in technical_skills.get("development", [])
                if skill in ["C#", ".NET", "ASP.NET Core", "SQL"]
            ]

        else:
            relevant_skills = all_skills

        relevant_matched = [
            skill for skill in matched_skills
            if skill in relevant_skills
        ]

        if relevant_skills:
            skill_score = (
                len(relevant_matched) / len(relevant_skills)
            ) * 80
        else:
            skill_score = 0

        # Give an additional score for a matching job title
        if matched_role:
            role_score = 20
        elif any(word in title.lower() for word in
                 ["developer", "engineer", "programmer"]):
            role_score = 12
        else:
            role_score = 0

        total_score = round(skill_score + role_score, 1)

        # Identify skills not mentioned in the listing
        missing_skills = [
            skill for skill in relevant_skills
            if skill not in relevant_matched
        ]

        job_result = job.copy()

        job_result["match_score"] = total_score
        job_result["matched_role"] = matched_role or "General Software Role"
        job_result["matched_skills"] = matched_skills
        job_result["missing_skills"] = missing_skills

        matched_jobs.append(job_result)

    # Highest match score first
    matched_jobs.sort(
        key=lambda job: job["match_score"],
        reverse=True
    )

    return matched_jobs


def evaluate_job_with_ai(job, profile):

    job_description = job.get("description", "")

    if not job_description:
        return (
            "This saved job does not contain a job description. "
            "Please provide the full job description to evaluate it."
        )

    # Keep the prompt manageable for the local AI model
    job_description = job_description[:8000]

    profile_text = json.dumps(profile, indent=2)

    system_prompt = """
    You are an experienced technical career advisor.

    Evaluate job opportunities honestly using the candidate's
    career profile and the job description.

    Follow these rules:
    1. Never invent the candidate's experience or skills.
    2. Separate skills the candidate has from skills not mentioned.
    3. Do not assume a skill is missing just because the resume
       does not mention it.
    4. Identify important job requirements.
    5. Explain the suitability of the role in simple English.
    6. Give practical preparation suggestions.
    7. Do not guarantee interviews or job offers.

    Use these headings in your response:

    1. Overall Suitability
    2. Why This Job Matches
    3. Relevant Existing Skills
    4. Skills to Learn or Verify
    5. Important Job Requirements
    6. Preparation Before Applying
    7. Final Recommendation
    """

    user_prompt = f"""
    CANDIDATE PROFILE:
    {profile_text}

    JOB TITLE:
    {job.get("title", "Not specified")}

    COMPANY:
    {job.get("company", "Not specified")}

    JOB DESCRIPTION:
    {job_description}

    Evaluate this opportunity for the candidate.
    """

    try:
        response = ollama.chat(
            model="llama3.2:1b",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
        )

        return response["message"]["content"]

    except Exception as error:
        return f"AI evaluation failed: {error}"



def match_email_jobs(jobs, profile):
    """
    Preliminary matching for jobs extracted from email alerts.
    Uses job titles and preferred locations only.
    Does not assume missing skills from incomplete descriptions.
    """

    preferred_locations = [
        location.lower()
        for location in profile.get("preferred_location", [])
    ]

    # Technical career tracks and their title keywords
    
    role_groups = {
    "SAP BTP / CAP Developer": [
        "sap btp",
        "sap cap",
        "capm",
        "sap capm",
        "cds",
        "fiori",
        "ui5",
        "cloud foundry",
        "sap hana"
    ],

    "SAP Integration Developer": [
        "sap integration",
        "integration developer",
        "integration engineer",
        "odata",
        "enterprise integration",
        "sap cloud connector"
    ],

    "SAP Backend Developer": [
        "sap backend",
        "sap developer",
        "sap technical consultant"
    ],

    "Generative AI / Agentic AI Developer": [
        "generative ai",
        "agentic ai",
        "multi-agent",
        "langgraph",
        "langchain",
        "rag",
        "ai developer",
        "ai engineer",
        "ai application"
    ],

    "Node.js / Backend Developer": [
        "node.js",
        "nodejs",
        "backend developer",
        "backend engineer",
        "software backend"
    ]
}
    engineering_keywords = [
    "developer",
    "engineer",
    "software",
    "programmer",
    "technical",
    "consultant",
    "specialist"
]

    results = []

    for job in jobs:

        title = job.get("title", "").lower()
        location = job.get("location", "").lower()

        matched_skills = []
        matched_tracks = []

        # Identify technical skills mentioned in the title
        for category, skills in profile.get(
            "technical_skills", {}
        ).items():

            for skill in skills:

                # Ignore single-character skills such as C
                # because job titles are too short for reliable matching.
                if len(skill.strip()) < 2:
                    continue

                pattern = (
                    r"(?<!\w)"
                    + re.escape(skill.lower())
                    + r"(?!\w)"
                )

                if re.search(pattern, title):
                    matched_skills.append(skill)

        # Identify matching career tracks
        for role, keywords in role_groups.items():

            if any(keyword in title for keyword in keywords):
                matched_tracks.append(role)

        # Calculate preliminary title relevance
        
        # Calculate preliminary title relevance
        score = 0

        # Strong relevance for a specific technical career track
        if matched_tracks:
            score += 60

        # General engineering/software role
        is_engineering_role = any(
            word in title
            for word in engineering_keywords
        )

        if is_engineering_role:
            score += 15

        # Preferred location
        location_aliases = {
            "pune": ["pune"],
            "bangalore": ["bangalore", "bengaluru"],
            "hyderabad": ["hyderabad"],
            "nagpur": ["nagpur"],
            "remote": ["remote"]
        }

        location_match = False

        for preferred in preferred_locations:

            aliases = location_aliases.get(
                preferred,
                [preferred]
            )

            if any(alias in location for alias in aliases):
                location_match = True
                break

        if location_match:
            score += 10

        # Do not award generic software points twice.
        score = min(score, 100)


        job_result = job.copy()

        job_result["match_score"] = score
        job_result["matched_role"] = (
            ", ".join(matched_tracks)
            if matched_tracks
            else "General Software Role"
        )
        job_result["matched_skills"] = list(
            dict.fromkeys(matched_skills)
        )

        job_result["missing_skills"] = []

        job_result["score_type"] = "Preliminary title-based match"
        print(
    "DEBUG:",
    title,
    "| Skills:", matched_skills,
    "| Tracks:", matched_tracks,
    "| Location:", location_match,
    "| Score:", score
)

        results.append(job_result)

    results.sort(
        key=lambda job: job["match_score"],
        reverse=True
    )

    return results


class JobPageParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.json_ld_scripts = []
        self.current_script = []
        self.inside_json_ld = False

    def handle_starttag(self, tag, attrs):

        if tag.lower() == "script":

            attributes = dict(attrs)

            if attributes.get("type", "").lower() == "application/ld+json":
                self.inside_json_ld = True
                self.current_script = []

    def handle_data(self, data):

        if self.inside_json_ld:
            self.current_script.append(data)

    def handle_endtag(self, tag):

        if tag.lower() == "script" and self.inside_json_ld:

            self.json_ld_scripts.append(
                "".join(self.current_script)
            )

            self.inside_json_ld = False
            self.current_script = []


def find_job_description(data):

    if isinstance(data, list):

        for item in data:
            result = find_job_description(item)

            if result:
                return result

    elif isinstance(data, dict):

        job_type = data.get("@type", [])

        if isinstance(job_type, str):
            job_type = [job_type]

        if "JobPosting" in job_type:

            description = data.get("description", "")

            if description:
                return description

        # Check nested JSON-LD objects
        for value in data.values():

            if isinstance(value, (dict, list)):

                result = find_job_description(value)

                if result:
                    return result

    return ""



def fetch_job_description(job):

    url = job.get("url", "")

    if not url:
        print("Job URL unavailable.")
        return job

    parsed_url = urlparse(url)

    hostname = (parsed_url.hostname or "").lower()

    # Skip LinkedIn pages
    if hostname == "linkedin.com" or hostname.endswith(".linkedin.com"):
        print("LinkedIn description retrieval skipped.")
        return job

    try:

        if parsed_url.scheme != "https":
            return job

        print(
            f"\nTrying to retrieve description for: "
            f"{job.get('title', 'Unknown job')}"
        )

        response = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0"
            },
            timeout=15
        )

        if response.status_code != 200:
            print("Description unavailable:", response.status_code)
            return job

        parser = JobPageParser()
        parser.feed(response.text)

        description = ""

        for script in parser.json_ld_scripts:

            try:
                data = json.loads(script)

                description = find_job_description(data)

                if description:
                    break

            except (ValueError, TypeError):
                continue

        if description:

            description = re.sub(
                r"<[^>]+>",
                " ",
                description
            )

            description = unescape(description)
            description = " ".join(description.split())

            job["description"] = description
            job["description_available"] = True

            print("Job description retrieved successfully!")

        else:

            print("Full job description not found.")

            job["description"] = ""
            job["description_available"] = False

    except requests.exceptions.RequestException as error:

        print("Could not retrieve job description:", error)

    except Exception as error:

        print("Description retrieval error:", error)

    return job



def evaluate_email_job_match(job, profile):
    """
    Evaluate a job using Ollama.

    If the full job description is unavailable,
    evaluate using available job listing information.

    The result must clearly identify the evaluation basis.
    """

    import json
    import ollama

    job_description = job.get("description", "")

    evaluation_basis = (
        "Full job description"
        if job_description and job_description.strip()
        else "Job title and available listing information only"
    )

    job_information = {
        "title": job.get("title", "Not available"),
        "company": job.get("company", "Not available"),
        "location": job.get("location", "Not available"),
        "job_description": job_description or "Not available",
        "preliminary_matched_role": job.get("matched_role", "Not available"),
        "preliminary_matched_skills": job.get("matched_skills", []),
        "preliminary_missing_skills": job.get("missing_skills", []),
    }

    prompt = f"""
You are an expert technical recruiter.

Evaluate this job against the candidate's actual career profile.

CANDIDATE PROFILE:
{json.dumps(profile, indent=2)}

JOB INFORMATION:
{json.dumps(job_information, indent=2)}

EVALUATION RULES:

1. Compare the job with the candidate's actual professional experience.
2. Consider the candidate's target roles and technical skills.
3. Do not invent job responsibilities or required skills.
4. Do not assume that learning a technology means professional experience.
5. If the full job description is unavailable, use only the job title,
   company, location and available listing information.
6. When the description is unavailable, be conservative and explicitly
   mention that the evaluation is preliminary.
7. Do not invent missing requirements.
8. Give a match score between 0 and 100.
9. Recommend one of:
   Strong Match, Good Match, Partial Match, Poor Match,
   or Insufficient Information.

Return ONLY valid JSON in this format:

{{
    "match_score": 75,
    "recommendation": "Good Match",
    "reason": "Explain why this job matches the candidate.",
    "matched_skills": ["SAP BTP", "Node.js"],
    "missing_skills": ["Skill to verify"],
    "confidence": "Medium"
}}
"""

    try:
        response = ollama.chat(
            model="llama3.2:1b",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            format="json"
        )

        result = json.loads(response["message"]["content"])

        score = int(result.get("match_score", 0))
        score = max(0, min(100, score))

        return {
            "ai_evaluated": True,
            "ai_match_score": score,
            "ai_recommendation": result.get(
                "recommendation",
                "Insufficient Information"
            ),
            "ai_reason": result.get("reason", ""),
            "ai_matched_skills": result.get("matched_skills", []),
            "ai_missing_skills": result.get("missing_skills", []),
            "ai_confidence": result.get("confidence", "Low"),
            "evaluation_basis": evaluation_basis,
        }

    except Exception as error:
        print(f"AI job evaluation failed: {error}")

        return {
            "ai_evaluated": False,
            "ai_match_score": None,
            "ai_recommendation": "Evaluation Failed",
            "ai_reason": str(error),
            "ai_matched_skills": [],
            "ai_missing_skills": [],
            "ai_confidence": "None",
            "evaluation_basis": evaluation_basis,
        }



def rank_email_jobs_with_ai(jobs, profile):
    """
    Apply AI evaluation to Gmail jobs and rank them.
    Existing preliminary matching remains unchanged.
    """

    evaluated_jobs = []

    for job in jobs:

        job_result = job.copy()

        preliminary_score = float(
            job_result.get("match_score", 0)
        )

        ai_result = evaluate_email_job_match(
            job_result,
            profile
        )

        job_result.update(ai_result)

        if ai_result["ai_evaluated"]:

            final_score = (
                ai_result["ai_match_score"] * 0.70
                + preliminary_score * 0.30
            )

            job_result["final_match_score"] = round(
                final_score, 1
            )

            job_result["score_type"] = (
                "AI + preliminary matching"
            )

        else:

            job_result["final_match_score"] = round(
                preliminary_score, 1
            )

            job_result["score_type"] = (
                "Preliminary title-based match only"
            )

        evaluated_jobs.append(job_result)

    evaluated_jobs.sort(
        key=lambda item: item["final_match_score"],
        reverse=True
    )

    return evaluated_jobs
