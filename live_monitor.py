
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from scraper import scrape_saved_html
from database import create_table, get_new_jobs
from monitor_agent import notify_new_jobs


load_dotenv()

BASE_URL = "https://codeunnati.edunetfoundation.com"
LOGIN_URL = BASE_URL + "/login"
JOBS_URL = BASE_URL + "/apply-job"


def run_live_monitor():

    print("\n===================================")
    print("Starting Code Unnati Job Monitor")
    print("===================================")

    email = os.getenv("CODEUNNATI_EMAIL")
    password = os.getenv("CODEUNNATI_PASSWORD")

    if not email or not password:
        raise ValueError("Code Unnati credentials are missing.")

    options = webdriver.ChromeOptions()

    # Cloud Chrome configuration
    if os.getenv("GITHUB_ACTIONS") == "true":
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
    else:
        options.add_argument("--start-maximized")

    driver = None

    try:
        driver = webdriver.Chrome(options=options)
        wait = WebDriverWait(driver, 30)

        # STEP 1: Login
        print("\nStep 1: Opening login page...")
        driver.get(LOGIN_URL)

        print("Step 2: Entering credentials...")

        email_field = wait.until(
            EC.visibility_of_element_located((By.ID, "email"))
        )
        email_field.clear()
        email_field.send_keys(email)

        password_field = driver.find_element(By.ID, "password")
        password_field.clear()
        password_field.send_keys(password)

        # STEP 3: Submit login
        print("Step 3: Submitting login form...")

        login_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "button.login-btn")
            )
        )
        login_button.click()

        # STEP 4: Confirm login
        print("Step 4: Checking login result...")

        try:
            wait.until(
                lambda d: (
                    "/login" not in d.current_url
                    and (
                        "/apply-job" in d.current_url
                        or "student-dashboard" in d.current_url
                    )
                )
            )
        except TimeoutException:
            raise RuntimeError(
                "Login could not be confirmed. Check login page and credentials."
            )

        print("Login successful!")

        # STEP 5: Open job listings
        print("\nStep 5: Opening Apply Job page...")
        driver.get(JOBS_URL)

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.card.overflow-hidden")
            )
        )

        time.sleep(3)

        # STEP 6: Save HTML
        print("Step 6: Saving job listings...")

        Path("logged_in_jobs.html").write_text(
            driver.page_source,
            encoding="utf-8"
        )

        print("Website data saved.")

        # STEP 7: Extract jobs
        print("\nStep 7: Extracting jobs...")

        jobs = scrape_saved_html()
        print("Total jobs extracted:", len(jobs))

        if not jobs:
            raise RuntimeError(
                "No jobs extracted. Database was not updated."
            )

        # STEP 8: Prepare links
        for job in jobs:
            link = job.get("job_url", "")

            if link.startswith("/"):
                link = BASE_URL + link

            job["link"] = link

        # STEP 9: Database check
        print("\nStep 8: Checking database...")

        create_table()
        new_jobs = get_new_jobs(jobs)

        print("New jobs detected:", len(new_jobs))

        # STEP 10: Email notifications
        if new_jobs:
            print("\nStep 9: Sending notifications...")
            results = notify_new_jobs(new_jobs)
            print("Notification results:", results)
        else:
            print("No new jobs. No emails sent.")

        print("\nMonitoring completed successfully.")

    except Exception as error:
        print("\nMonitoring error:", type(error).__name__)
        print("Error details:", str(error))
        raise

    finally:
        if driver:
            driver.quit()
            print("Chrome closed.")


if __name__ == "__main__":
    run_live_monitor()
