
from bs4 import BeautifulSoup
from pathlib import Path
import json
import re

HTML_FILE = "logged_in_jobs.html"


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def get_label_value(card, label):
    """Find a field using its bold label."""
    for strong in card.find_all("b"):
        if clean(strong.get_text()) == label:
            parent = strong.parent
            text = clean(parent.get_text(" ", strip=True))
            return clean(text.replace(label, "", 1))

    return ""


def extract_job(card):
    # Job title and details URL
    heading = card.select_one("h3.text-primary")

    if not heading:
        return None

    title = clean(heading.get_text())
    title_link = heading.find_parent("a")

    job_url = title_link.get("href", "") if title_link else ""

    # Company
    company_tag = card.select_one("p.lead strong")
    company = clean(company_tag.get_text()) if company_tag else ""

    # Main information
    info_items = card.select("ul.icon-card-1")

    salary = ""
    qualification = ""
    job_type = ""
    placement_status = ""
    application_status = ""
    location = ""
    job_city = ""
    skills = []

    if len(info_items) >= 1:
        items = info_items[0].find_all("li", recursive=False)

        if len(items) >= 3:
            salary = clean(items[0].get_text())
            qualification = clean(items[1].get_text())
            job_type = clean(items[2].get_text())

    if len(info_items) >= 2:
        for item in info_items[1].find_all("li", recursive=False):
            text = clean(item.get_text(" ", strip=True))

            if "Placement Status:" in text:
                placement_status = clean(
                    text.replace("Placement Status:", "", 1)
                )

            elif "Application Status:" in text:
                application_status = clean(
                    text.replace("Application Status:", "", 1)
                )

    if len(info_items) >= 3:
        items = info_items[2].find_all("li", recursive=False)

        if len(items) >= 1:
            location = clean(items[0].get_text())

        if len(items) >= 2:
            job_city = clean(
                items[1].get_text().replace("Job City:", "", 1)
            )

    # Skills
    for badge in card.select("span.badge"):
        skill = clean(badge.get_text())
        if skill:
            skills.append(skill)

    # Additional requirements and deadline
    additional_requirements = ""
    deadline = ""

    for strong in card.find_all("strong"):
        if clean(strong.get_text()) == "Additional Job Requirement:":
            parent = strong.find_parent("li")
            if parent:
                additional_requirements = clean(
                    parent.get_text(" ", strip=True)
                )
                break

    match = re.search(
        r"Application Deadline:\s*(.*?)(?=$)",
        additional_requirements,
        re.IGNORECASE
    )

    if match:
        deadline = clean(match.group(1))

    # Job description PDF link
    pdf_link = ""

    for link in card.find_all("a", href=True):
        if "Download" in clean(link.get_text()):
            pdf_link = link["href"]
            break

    return {
        "job_id": job_url.rstrip("/").split("/")[-1],
        "title": title,
        "company": company,
        "salary": salary,
        "qualification": qualification,
        "job_type": job_type,
        "placement_status": placement_status,
        "application_status": application_status,
        "location": location,
        "job_city": job_city,
        "skills": skills,
        "additional_requirements": additional_requirements,
        "deadline": deadline,
        "job_url": job_url,
        "pdf_url": pdf_link
    }


def scrape_saved_html():
    path = Path(HTML_FILE)

    if not path.exists():
        raise FileNotFoundError(
            f"{HTML_FILE} not found. Run capture_portal.py first."
        )

    soup = BeautifulSoup(
        path.read_text(encoding="utf-8"),
        "html.parser"
    )

    cards = soup.select("div.card.overflow-hidden")

    jobs = []

    for card in cards:
        job = extract_job(card)

        if job and job["job_id"]:
            jobs.append(job)

    # Remove duplicate job IDs
    unique_jobs = {
        job["job_id"]: job
        for job in jobs
    }

    return list(unique_jobs.values())


if __name__ == "__main__":
    jobs = scrape_saved_html()

    print(f"\nTotal unique jobs extracted: {len(jobs)}")

    for index, job in enumerate(jobs, start=1):
        print(f"\n{'=' * 45}")
        print(f"JOB {index}")
        print(f"{'=' * 45}")

        print("Title:", job["title"])
        print("Company:", job["company"])
        print("Salary:", job["salary"])
        print("Qualification:", job["qualification"])
        print("Location:", job["job_city"])
        print("Application Status:", job["application_status"])
        print("Deadline:", job["deadline"])
        print("Skills:", ", ".join(job["skills"]))
        print("Job URL:", job["job_url"])

    # Save extracted jobs for inspection
    Path("scraped_jobs.json").write_text(
        json.dumps(jobs, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\nSaved extracted jobs to scraped_jobs.json")
