
import schedule
import time
from datetime import datetime

from live_monitor import run_live_monitor


def monitor_jobs():

    print("\n" + "=" * 50)
    print("JOB MONITOR:", datetime.now())
    print("=" * 50)

    try:
        run_live_monitor()

    except Exception as error:
        print("Monitoring failed:", type(error).__name__)


# First scan immediately
monitor_jobs()

# Repeat every 15 minutes
schedule.every(15).minutes.do(monitor_jobs)

print("\nAutomatic monitoring started!")
print("Checking Code Unnati every 15 minutes.")
print("Press CTRL + C to stop.")

while True:
    schedule.run_pending()
    time.sleep(5)
