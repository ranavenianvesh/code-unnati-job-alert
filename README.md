# Code Unnati Automated Job Alert System 

## Problem
Students need to repeatedly visit the Code Unnati portal to check for new job opportunities. This can make them miss newly published listings.

## Solution
An automated job monitoring system that detects newly posted jobs and sends email notifications to registered students.

## Features
- Automated job portal monitoring
- New job detection
- Duplicate alert prevention
- Email notifications with job details
- Multiple email recipients
- Scheduled execution using GitHub Actions

## Technologies
- Python
- Selenium
- BeautifulSoup
- SQLite
- GitHub Actions
- Gmail SMTP

## How it works
1. Automatically opens the Code Unnati job portal.
2. Extracts available job listings.
3. Compares listings with previously stored jobs.
4. Detects newly published jobs.
5. Sends email notifications to registered recipients.

## Testing
The system was monitored and tested for three days to verify scheduled executions, job detection and email notifications.

## Developer
Ranaveni Anvesh

## GitHub Repository
https://github.com/ranavenianvesh/code-unnati-job-alert
## Project Screenshots

### GitHub Actions – Automated Monitoring
![GitHub Actions](project-screenshots/github_actions_success.png)

### Automated Job Email Alerts
![Job Alert 1](project-screenshots/job%20alert%201.jpeg)

![Job Alert 2](project-screenshots/job%20alert%202.jpeg)
