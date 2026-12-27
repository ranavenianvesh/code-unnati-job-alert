
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pathlib import Path
import time

from scraper import scrape_saved_html
from database import create_table, get_new_jobs
from monitor_agent import notify_new_jobs

BASE_URL = "https://codeunnati.edunetfoundation.com"
PROFILE_PATH = r"C:\job-alert-system\chrome_profile"


def run_live_monitor():

    print("\nStarting Code Unnati Job Monitor...")

    options = webdriver.ChromeOptions()
    options.add_argument(f"--user-data-dir={PROFILE_PATH}")
    options.add_argument("--start-maximized")

    driver = None

    try:
        driver = webdriver.Chrome(options=options)
        wait = WebDriverWait(driver, 30)

        driver.get(BASE_URL + "/apply-job")

        print("Opening Code Unnati Apply Job page...")

        # Wait for authenticated job listings
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.card.overflow-hidden")
            )
        )

        time.sleep(3)

        # Cancel consent popup only
        cancel_buttons = driver.find_elements(
            By.XPATH,
            "//button[normalize-space()='Cancel']"
        )

        for button in cancel_buttons:
            if button.is_displayed():
                button.click()
                print("Consent popup cancelled.")
                break

        time.sleep(2)

        # Save latest website HTML
        Path("logged_in_jobs.html").write_text(
            driver.page_source,
            encoding="utf-8"
        )

        print("Latest website data saved.")

        # Extract jobs
        jobs = scrape_saved_html()
        print("Jobs extracted:", len(jobs))

        if not jobs:
            print("No jobs extracted. Database was not updated.")
            return

        # Prepare email application links
        for job in jobs:
            link = job.get("job_url", "")

            if link.startswith("/"):
                link = BASE_URL + link

            job["link"] = link

        # Compare with database
        create_table()
        new_jobs = get_new_jobs(jobs)

        print("New jobs detected:", len(new_jobs))

        # Send alerts
        if new_jobs:
            print("Sending email notifications...")
            results = notify_new_jobs(new_jobs)
            print("Notification results:", results)
        else:
            print("No new jobs. No emails sent.")

        print("Monitoring completed successfully.")

    except Exception as error:
        print("Monitoring error:", type(error).__name__)
        print("Please check your login session and website.")

    finally:
        if driver:
            driver.quit()
            print("Chrome closed.")


if __name__ == "__main__":
    run_live_monitor()
