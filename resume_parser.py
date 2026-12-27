
from pypdf import PdfReader

from pathlib import Path

RESUME_PATH = Path(
    r"C:\Users\prach\Documents\PersonalAIJobAgent\Mayank_Sharma_SAP_BTP_Developer_Resume.pdf"
)


def extract_resume_text():
    if not RESUME_PATH.exists():
        print("Resume file not found. Please check the file path.")
        return

    reader = PdfReader(str(RESUME_PATH))

    resume_text = ""

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        resume_text += f"\n--- Page {page_number} ---\n"
        resume_text += page_text

    print("\n========== RESUME CONTENT ==========\n")
    print(resume_text)

    print("\n========== EXTRACTION COMPLETE ==========")


if __name__ == "__main__":
    extract_resume_text()
