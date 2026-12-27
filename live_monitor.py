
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


# Load environment variables from .env
load_dotenv()

BASE_URL = "https://codeunnati.edunetfoundation.com"
LOGIN_URL = BASE_URL + "/login"
JOBS_URL = BASE_URL + "/apply-job"


def run_live_monitor():

    print("\n===================================")
    print("Starting Code Unnati Job Monitor")
    print("===================================")

    # Read login credentials
    email = os.getenv("CODEUNNATI_EMAIL")
    password = os.getenv("CODEUNNATI_PASSWORD")

    if not email or not password:
        print("ERROR: Code Unnati credentials are missing.")
        print("Check CODEUNNATI_EMAIL and CODEUNNATI_PASSWORD in .env")
        return

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = None

    try:
        # Start Chrome
        driver = webdriver.Chrome(options=options)
        wait = WebDriverWait(driver, 30)

        # STEP 1: Open login page
        print("\nStep 1: Opening Code Unnati login page...")

        driver.get(LOGIN_URL)

        # STEP 2: Enter email
        print("Step 2: Entering login details...")

        email_field = wait.until(
            EC.visibility_of_element_located(
                (By.ID, "email")
            )
        )

        email_field.clear()
        email_field.send_keys(email)

        # STEP 3: Enter password
        password_field = driver.find_element(
            By.ID, "password"
        )

        password_field.clear()
        password_field.send_keys(password)

        # STEP 4: Click login
        print("Step 3: Submitting login form...")

        login_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "button.login-btn")
            )
        )

        login_button.click()

        # STEP 5: Wait for login result
        print("Step 4: Waiting for login result...")

        try:
            wait.until(
                lambda d: (
                    "/login" not in d.current_url
                    and "/apply-job" in d.current_url
                    or "student-dashboard" in d.current_url
                )
            )
        except TimeoutException:
            print("Login could not be confirmed.")
            print("Current page:", driver.current_url)
            print("Check your credentials or login-page validation.")
            return

        print("Login submitted successfully.")

        # STEP 6: Open job listings
        print("\nStep 5: Opening Apply Job page...")

        driver.get(JOBS_URL)

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.card.overflow-hidden")
            )
        )

        time.sleep(3)

        # STEP 7: Save website HTML
        print("Step 6: Saving job listings...")

        html_path = Path("logged_in_jobs.html")

        html_path.write_text(
            driver.page_source,
            encoding="utf-8"
        )

        print("Website HTML saved successfully.")

        # STEP 8: Extract jobs
        print("\nStep 7: Extracting jobs...")

        jobs = scrape_saved_html()

        print("Total jobs extracted:", len(jobs))

        if not jobs:
            print("No jobs found. Database not updated.")
            return

        # STEP 9: Prepare job links
        for job in jobs:

            link = job.get("job_url", "")

            if link.startswith("/"):
                link = BASE_URL + link

            job["link"] = link

        # STEP 10: Check database
        print("\nStep 8: Checking database...")

        create_table()

        new_jobs = get_new_jobs(jobs)

        print("New jobs detected:", len(new_jobs))

        # STEP 11: Send email notifications
        if new_jobs:

            print("\nStep 9: Sending email notifications...")

            results = notify_new_jobs(new_jobs)

            print("Notification results:", results)

        else:

            print("No new jobs. No emails sent.")

        print("\n===================================")
        print("Monitoring completed successfully.")
        print("===================================")

    except Exception as error:

        print("\nMonitoring error:", type(error).__name__)
        print("Error details:", str(error))

    finally:

        if driver:
            driver.quit()
            print("\nChrome closed.")


if __name__ == "__main__":
    run_live_monitor()
