from agent import agent
from gmail_reader import authenticate_gmail
from job_email_parser import get_job_alerts
from job_tools import (
    analyze_job_description,
    search_remote_jobs,
    match_jobs,
    evaluate_job_with_ai,
    match_email_jobs,fetch_job_description
)
from job_tracker import (
    track_job,
    get_tracked_jobs,
    update_job_status
)


def main():

    print("====================================")
    print("     PERSONAL AI JOB SEARCH AGENT")
    print("====================================")

    print(agent.introduce())

    while True:

        user_input = input("\nYou: ").strip()

        if user_input.lower() in ["exit", "quit", "bye"]:

            print("Agent: Goodbye! All the best for your career!")
            break

        try:

            # Tool 1: Analyze a job description
            if user_input.lower() == "/analyze":

                print("\nPaste the job description below:")

                job_description = input("Job Description: ")

                result = analyze_job_description(
                    job_description,
                    agent.profile
                )

                print("\nAgent:", result)

            # Tool 2: Search remote jobs
            elif user_input.lower().startswith("/search"):

                keyword = user_input[7:].strip()

                if not keyword:
                    keyword = input(
                        "Enter job keyword (e.g. .NET): "
                    ).strip()

                if not keyword:
                    print("Please enter a search keyword.")
                    continue

                print(f"\nSearching Remotive for: {keyword}")

                jobs = search_remote_jobs(keyword)

                if not jobs:
                    print("No matching jobs found.")
                    continue

                print(f"\nFound {len(jobs)} job listings:")

                for index, job in enumerate(jobs, start=1):

                    print(f"\n========== JOB {index} ==========")
                    print("Title:", job["title"])
                    print("Company:", job["company"])
                    print("Location:", job["location"])
                    print("Salary:", job["salary"])
                    print("Job Type:", job["job_type"])
                    print("Description:", job["description"])
                    print("Apply:", job["url"])
                    print("Source:", job["source"])
            
            elif user_input.lower().startswith("/match"):

                keyword = user_input[6:].strip()

                if not keyword:
                    keyword = input(
                        "Enter job keyword (e.g. developer): "
                    ).strip()

                if not keyword:
                    print("Please enter a search keyword.")
                    continue

                print(f"\nSearching and matching jobs for: {keyword}")

                jobs = search_remote_jobs(keyword)

                if not jobs:
                    print("No matching jobs found.")
                    continue

                ranked_jobs = match_jobs(jobs, agent.profile)

                print("\nTOP 5 PERSONALIZED JOB MATCHES")

                for index, job in enumerate(ranked_jobs[:5], start=1):

                    print(f"\n========== JOB {index} ==========")

                    print("Title:", job["title"])
                    print("Company:", job["company"])
                    print("Location:", job["location"])

                    print("Match Score:", job["match_score"], "%")

                    print("Matching Role:", job["matched_role"])

                    print("Matched Skills:", 
                        ", ".join(job["matched_skills"]) or "None found")

                    print("Skills Not Mentioned:",
                        ", ".join(job["missing_skills"]) or "None")

                    print("Salary:", job["salary"])
                    print("Apply:", job["url"])
                    print("Source:", job["source"])
            
            elif user_input.lower() == "/tracked":

                jobs = get_tracked_jobs()

                if not jobs:
                    print("\nYou haven't saved any jobs yet.")
                    continue

                print("\nYOUR SAVED JOBS")

                for index, job in enumerate(jobs, start=1):
                    print(f"\n========== JOB {index} ==========")
                    print("Title:", job["title"])
                    print("Company:", job["company"])
                    print("Location:", job["location"])
                    print("Match Score:", job["match_score"], "%")
                    print("Status:", job["status"])
                    print("Date Added:", job["date_added"])
                    print("Apply:", job["url"])


            
            elif user_input.lower().startswith("/track"):

                keyword = user_input[6:].strip()

                if not keyword:
                    keyword = input("Enter job keyword: ").strip()

                if not keyword:
                    print("Please enter a keyword.")
                    continue

                print(f"\nSearching jobs for: {keyword}")

                jobs = search_remote_jobs(keyword)

                if not jobs:
                    print("No jobs found.")
                    continue

                ranked_jobs = match_jobs(jobs, agent.profile)
                top_jobs = ranked_jobs[:5]

                print("\nTOP 5 JOBS")

                for index, job in enumerate(top_jobs, start=1):
                    print(f"\n{index}. {job['title']}")
                    print("Company:", job["company"])
                    print("Match Score:", job["match_score"], "%")
                    print("Apply:", job["url"])

                choice = input(
                    "\nEnter job number to save (or 0 to cancel): "
                ).strip()

                if choice.isdigit():
                    selected = int(choice)

                    if 1 <= selected <= len(top_jobs):
                        result = track_job(top_jobs[selected - 1])
                        print("\nAgent:", result)

                    elif selected == 0:
                        print("No job saved.")

                    else:
                        print("Invalid job number.")

                else:
                    print("Please enter a valid number.")

            
            elif user_input.lower() == "/evaluate":

                jobs = get_tracked_jobs()

                if not jobs:
                    print("\nNo saved jobs available.")
                    continue

                print("\nSELECT A JOB TO EVALUATE")

                for index, job in enumerate(jobs, start=1):
                    print(
                        f"{index}. {job['title']} - {job['company']}"
                    )

                choice = input("\nEnter job number: ").strip()

                if not choice.isdigit():
                    print("Please enter a valid number.")
                    continue

                selected = int(choice)

                if selected < 1 or selected > len(jobs):
                    print("Invalid job number.")
                    continue

                selected_job = jobs[selected - 1].copy()

                # Older saved jobs may not have descriptions
                if not selected_job.get("description"):

                    print("\nThis saved job has no stored description.")
                    print("Paste the full job description below.")
                    print("Type END on a new line when finished.")

                    description_lines = []

                    while True:
                        line = input()

                        if line.strip().upper() == "END":
                            break

                        description_lines.append(line)

                    selected_job["description"] = "\n".join(
                        description_lines
                    )

                if not selected_job["description"].strip():
                    print("No job description provided.")
                    continue

                print("\nAI is evaluating this job...")
                print("Please wait...\n")

                result = evaluate_job_with_ai(
                    selected_job,
                    agent.profile
                )

                print("\n========== AI JOB EVALUATION ==========")
                print("Job:", selected_job["title"])
                print("Company:", selected_job["company"])
                print("\n", result)


            
            # Tool: Find, match and track jobs from Gmail alerts
            elif user_input.lower() == "/emailjobs":

                print("\nConnecting to Gmail...")
                gmail_service = authenticate_gmail()

                print("\nReading job alert emails...")
                jobs = get_job_alerts(
                    gmail_service,
                    max_results=10
                )

                if not jobs:
                    print("\nNo structured jobs found in Gmail.")
                    continue

                print(f"\nTotal unique jobs collected: {len(jobs)}")

                print("\nTrying to retrieve available job descriptions...")

                enriched_jobs = []

                for job in jobs:
                    enriched_job = fetch_job_description(job)
                    enriched_jobs.append(enriched_job)

                print("\nMatching Gmail jobs with your career profile...")

                ranked_jobs = match_email_jobs(enriched_jobs, agent.profile)

                print("\n========== GMAIL JOB MATCHES ==========")

                for index, job in enumerate(ranked_jobs, start=1):

                    print(f"\n========== JOB {index} ==========")

                    print("Title:", job["title"])
                    print("Company:", job["company"])
                    print("Location:", job["location"])

                    print("Preliminary Title-Based Match:", job["match_score"], "%")
                    print("Matching Role:", job["matched_role"])

                    print(
                        "Matched Skills:",
                        ", ".join(job["matched_skills"]) or "None found"
                    )

                    print("Apply:", job["url"])
                    print("Source:", job["source"])

                    description = job.get("description", "")

                    if description and description.strip():

                        print("\nDescription available!")
                        print("AI is evaluating this job...")

                        result = evaluate_job_with_ai(
                            job,
                            agent.profile
                        )

                        print("\n========== DETAILED AI EVALUATION ==========")
                        print(result)

                    else:

                        print("\nDescription: Not available")
                        print("Evaluation: Preliminary title-based matching only.")

                # Ask user which jobs should be saved
                print("\n========== SAVE JOBS TO TRACKER ==========")

                choice = input(
                    "\nEnter job numbers separated by commas (e.g. 1, 3, 5). "
                    "Enter 0 to skip: "
                ).strip()

                if choice == "0" or not choice:
                    print("\nNo jobs selected for tracking.")
                    continue

                try:

                    selected_numbers = list(dict.fromkeys(
                        int(number.strip())
                        for number in choice.split(",")
                    ))

                    if any(
                        number < 1 or number > len(ranked_jobs)
                        for number in selected_numbers
                    ):
                        print("\nInvalid job number. No jobs were saved.")
                        continue

                    saved_count = 0
                    duplicate_count = 0

                    for number in selected_numbers:

                        selected_job = ranked_jobs[number - 1]

                        result = track_job(selected_job)

                        if result == "Job saved successfully!":
                            saved_count += 1
                            print(f"Saved: {selected_job['title']}")

                        elif result == "This job is already in your tracker.":
                            duplicate_count += 1
                            print(f"Already tracked: {selected_job['title']}")

                        else:
                            print(result)

                    print("\n========== TRACKING SUMMARY ==========")
                    print("Successfully saved:", saved_count)
                    print("Already tracked:", duplicate_count)

                    print("\nUse /tracked to view your saved jobs.")

                except ValueError:
                    print("\nInvalid input. Please enter numbers separated by commas.")


                else:

                    print("\nDescription: Not available")
                    print("Evaluation: Preliminary title-based matching only.")


            # Normal AI conversation
            else:

                response = agent.chat(user_input)

                print("\nAgent:", response)

        except Exception as error:

            print("\nSomething went wrong:", error)


if __name__ == "__main__":
    main()
