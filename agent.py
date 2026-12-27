
import ollama
import json

from pathlib import Path
from config import APP_NAME, AGENT_ROLE


class JobSearchAgent:

    def __init__(self):

        self.name = APP_NAME

        # Load career profile
        profile_path = Path(__file__).parent / "career_profile.json"

        with open(profile_path, "r", encoding="utf-8") as file:
            self.profile = json.load(file)

        # Give career information to the AI
        profile_information = json.dumps(
            self.profile,
            indent=4
        )

        system_instructions = f"""
        {AGENT_ROLE}

        Here is the user's career profile:

        {profile_information}

        IMPORTANT INSTRUCTIONS:

        1. Understand the user's career goals.
        2. Recommend jobs based on their actual skills.
        3. Prioritize opportunities with good salary growth.
        4. Do not invent experience or qualifications.
        5. If information is missing, ask the user.
        6. Explain technical and career concepts simply.
        7. Do not assume that learning a technology
           means the user has professional experience in it.
        """

        # Store conversation history
        self.messages = [
            {
                "role": "system",
                "content": system_instructions
            }
        ]

    def introduce(self):
        return f"""
        Hello! I am {self.name}.
        I am your personal AI career assistant.
        I understand your career profile and goals.
        How can I help you today?
        """

    def chat(self, user_message):

        self.messages.append({
            "role": "user",
            "content": user_message
        })

        response = ollama.chat(
            model="llama3.2:1b",
            messages=self.messages
        )

        ai_response = response["message"]["content"]

        self.messages.append({
            "role": "assistant",
            "content": ai_response
        })

        return ai_response


agent = JobSearchAgent()
