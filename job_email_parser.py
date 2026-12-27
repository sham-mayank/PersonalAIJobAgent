import base64
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

from gmail_reader import authenticate_gmail


class EmailHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.links = []

    def handle_data(self, data):
        text = data.strip()
        if text:
            self.text_parts.append(text)

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            attributes = dict(attrs)
            href = attributes.get("href")

            if href and href.startswith(("http://", "https://")):
                self.links.append(href)


def decode_email_body(data):
    if not data:
        return ""

    decoded = base64.urlsafe_b64decode(
        data + "=" * (-len(data) % 4)
    )

    return decoded.decode("utf-8", errors="replace")


def extract_parts(payload):
    text_parts = []
    links = []

    mime_type = payload.get("mimeType", "")

    body_data = payload.get("body", {}).get("data")

    if body_data:
        content = decode_email_body(body_data)

        if mime_type == "text/html":
            parser = EmailHTMLParser()
            parser.feed(content)

            text_parts.extend(parser.text_parts)
            links.extend(parser.links)

        else:
            text_parts.append(content)

    for part in payload.get("parts", []):
        child_text, child_links = extract_parts(part)
        text_parts.extend(child_text)
        links.extend(child_links)

    return text_parts, links



def get_job_alerts(service, max_results=10):

    query = (
        "newer_than:30d "
        "{from:linkedin.com from:naukri.com from:instahyre.com}"
    )

    response = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=max_results
    ).execute()

    messages = response.get("messages", [])

    print(f"\nFound {len(messages)} job-alert emails.")

    # Store jobs from all emails in one collection.
    all_jobs = {}

    for message in messages:

        email = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        payload = email.get("payload", {})
        headers = payload.get("headers", [])

        subject = ""
        sender = ""

        for header in headers:
            if header["name"].lower() == "subject":
                subject = header["value"]

            if header["name"].lower() == "from":
                sender = header["value"]

        body_parts, links = extract_parts(payload)
        body_text = "\n".join(body_parts)

        print("\n" + "=" * 60)
        print("SENDER:", sender)
        print("SUBJECT:", subject)

        job_records = extract_job_records(body_text, links)

        print(f"\nFound {len(job_records)} structured jobs:\n")

        for job in job_records:

            # Avoid adding the same job from multiple emails.
            all_jobs[job["job_id"]] = job

            print("Job Title:", job["title"])
            print("Company:", job["company"])
            print("Location:", job["location"])
            print("Job ID:", job["job_id"])
            print("URL:", job["url"])
            print("Source:", job["source"])
            print("-" * 60)

    # Return all unique jobs to the calling program.
    return list(all_jobs.values())



import re
from urllib.parse import urlparse

def extract_job_links(links):
    unique_jobs = {}

    for link in links:
        parsed = urlparse(link)

        if "linkedin.com" not in parsed.netloc:
            continue

        match = re.search(
            r"/(?:comm/)?jobs/view/(\d+)",
            parsed.path
        )

        if match:
            job_id = match.group(1)

            unique_jobs[job_id] = {
                "source": "LinkedIn",
                "job_id": job_id,
                "url": f"https://www.linkedin.com/jobs/view/{job_id}/"
            }

    return list(unique_jobs.values())

def extract_job_records(body_text, links):

    jobs = extract_job_links(links)

    # Split email content into individual lines
    lines = [
        line.strip()
        for line in body_text.splitlines()
        if line.strip()
    ]

    # Find positions of "View job" lines
    view_positions = [
        i for i, line in enumerate(lines)
        if re.search(r"View job", line, re.IGNORECASE)
    ]

    job_records = []

    for job_index, job in enumerate(jobs):

        job_id = job["job_id"]

        # Find the line containing this job ID
        view_index = next(
            (
                i for i, line in enumerate(lines)
                if job_id in line
            ),
            None
        )

        # If the URL is not present in the text,
        # associate it with the corresponding View job line.
        if view_index is None and job_index < len(view_positions):
            view_index = view_positions[job_index]

        if view_index is None:
            continue

        # Find the company alumni/connections line
        marker_index = None

        for i in range(view_index - 1, max(-1, view_index - 7), -1):
            if re.search(
                r"company alumni|connections?",
                lines[i],
                re.IGNORECASE
            ):
                marker_index = i
                break

        if marker_index is None:
            print(f"\nCould not identify details for job {job_id}")

            print("Debugging nearby email lines:")

            for i, line in enumerate(lines):
                if job_id in line:
                    start = max(0, i - 8)
                    end = min(len(lines), i + 3)

                    for j in range(start, end):
                        print(j, repr(lines[j]))

            continue

        # Collect the lines before the alumni/connections marker
        details = lines[max(0, marker_index - 5):marker_index]

        if len(details) < 3:
            print(f"Insufficient details for job {job_id}")
            continue

        title = details[-3]
        company = details[-2]
        location = details[-1]

        job_records.append({
            "title": title,
            "company": company,
            "location": location,
            "job_id": job_id,
            "url": job["url"],
            "source": job["source"],
            "description": "",
            "description_available": False
        })

    return job_records

if __name__ == "__main__":

    gmail_service = authenticate_gmail()

    get_job_alerts(gmail_service)