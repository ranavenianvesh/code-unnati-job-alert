
from pathlib import Path
import hashlib
import argparse
import html
import json
import logging
import os
import re
import smtplib
import sqlite3
import ssl
import time
from email.message import EmailMessage
from email.utils import formataddr

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"
RECIPIENTS_PATH = ROOT / "recipients.txt"
DATABASE_PATH = ROOT / "database.db"

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465

EMAIL_RE = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.I
)


logger = logging.getLogger(__name__)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s"
        )
    )
    logger.addHandler(handler)

logger.setLevel(logging.INFO)
logger.propagate = False


# Load local .env file when running on your laptop.
# GitHub Actions secrets are already supplied as environment variables.
load_dotenv(ENV_PATH, override=False)


def _clean_text(value):
    if value is None:
        return "Not provided"

    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, ensure_ascii=False)

    text = str(value).strip()

    return text if text else "Not provided"


def _valid_address(value):
    return bool(
        value
        and len(value) <= 254
        and EMAIL_RE.fullmatch(value.strip())
    )


def get_recipients(path=RECIPIENTS_PATH):
    """
    Read recipients from RECIPIENT_EMAILS environment variable.
    If unavailable, read from local recipients.txt.

    Supports comma, semicolon, or newline-separated addresses.
    Removes invalid and duplicate addresses.
    """

    env_recipients = os.getenv(
        "RECIPIENT_EMAILS", ""
    ).strip()

    if env_recipients:
        lines = re.split(r"[,;\n]+", env_recipients)

    else:
        try:
            lines = Path(path).read_text(
                encoding="utf-8-sig"
            ).splitlines()

        except OSError as exc:
            logger.error(
                "Could not read recipients file (%s).",
                type(exc).__name__
            )
            return []

    result = []
    seen = set()

    for line_number, line in enumerate(lines, 1):

        address = line.strip()

        if not address or address.startswith("#"):
            continue

        key = address.casefold()

        if not _valid_address(address):

            logger.warning(
                "Ignoring invalid recipient on entry %d.",
                line_number
            )

        elif key not in seen:

            seen.add(key)
            result.append(address)

    return result


def _job_fields(job):

    if not isinstance(job, dict):
        raise TypeError("job must be a dictionary")

    return {
        "Job title": _clean_text(job.get("title")),
        "Company": _clean_text(job.get("company")),
        "Salary": _clean_text(job.get("salary")),
        "Qualification": _clean_text(job.get("qualification")),
        "Location": _clean_text(job.get("location")),
        "Job description": _clean_text(job.get("description")),
        "Application deadline": _clean_text(job.get("deadline")),
        "Application link": _clean_text(job.get("link")),
    }


def _job_key(fields):

    raw = json.dumps(
        fields,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def _connect(database_path):

    connection = sqlite3.connect(
        str(database_path),
        timeout=15
    )

    connection.execute(
        "PRAGMA busy_timeout = 15000"
    )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS email_notification_log (
            job_key TEXT NOT NULL,
            recipient TEXT NOT NULL COLLATE NOCASE,
            sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (job_key, recipient)
        )
    """)

    return connection


def _already_sent(connection, key, recipient):

    return connection.execute(
        """
        SELECT 1
        FROM email_notification_log
        WHERE job_key = ? AND recipient = ?
        """,
        (key, recipient)
    ).fetchone() is not None


def _record_sent(connection, key, recipient):

    connection.execute(
        """
        INSERT OR IGNORE INTO email_notification_log
        (job_key, recipient)
        VALUES (?, ?)
        """,
        (key, recipient)
    )

    connection.commit()


def _message(sender, recipient, fields):

    title = fields["Job title"]

    msg = EmailMessage()

    msg["Subject"] = (
        f"New Code Unnati Job Alert: {title}"
    )

    msg["From"] = formataddr(
        ("Code Unnati Job Alerts", sender)
    )

    msg["To"] = recipient

    msg["List-Unsubscribe"] = (
        f"<mailto:{sender}?subject=unsubscribe>"
    )

    # Plain text email
    msg.set_content(
        "Hello,\n\n"
        "A new job listing was detected by "
        "Code Unnati Job Alert System.\n\n"
        +
        "\n".join(
            f"{name}:\n{value}"
            for name, value in fields.items()
        )
        +
        "\n\nTo stop receiving alerts, contact "
        "the job alert administrator.\n"
    )

    # HTML email
    rows = "".join(
        (
            f"<tr>"
            f"<th style='text-align:left;padding:8px;"
            f"border-bottom:1px solid #ddd'>"
            f"{html.escape(name)}</th>"
            f"<td style='padding:8px;"
            f"border-bottom:1px solid #ddd'>"
            f"{html.escape(value)}</td>"
            f"</tr>"
        )
        for name, value in fields.items()
    )

    msg.add_alternative(
        "<!doctype html>"
        "<html><body style='font-family:Arial,sans-serif;"
        "color:#202124'>"
        "<h2>New Code Unnati Job Alert</h2>"
        "<p>A new job listing was detected.</p>"
        f"<table style='border-collapse:collapse'>{rows}</table>"
        "<p>To stop receiving alerts, contact "
        "the job alert administrator.</p>"
        "</body></html>",
        subtype="html"
    )

    return msg


def _credentials():

    # Read credentials at call time.
    load_dotenv(ENV_PATH, override=False)

    sender = (
        os.getenv("SENDER_EMAIL") or ""
    ).strip()

    password = re.sub(
        r"\s+",
        "",
        os.getenv("SENDER_PASSWORD") or ""
    )

    if not _valid_address(sender) or not password:

        raise ValueError(
            "SENDER_EMAIL or SENDER_PASSWORD "
            "is missing or invalid."
        )

    return sender, password


def send_job_email(
    job,
    *,
    database_path=DATABASE_PATH,
    retries=3
):
    """
    Send individual job alerts to recipients.

    Each successful delivery is recorded in SQLite
    to prevent duplicate notifications on later runs.
    """

    try:

        sender, password = _credentials()

        fields = _job_fields(job)

        recipients = get_recipients()

        if not recipients:

            logger.warning(
                "No valid recipients configured; no email sent."
            )

            return False

    except (TypeError, ValueError) as exc:

        logger.error(
            "Email configuration/job error: %s",
            exc
        )

        return False

    key = _job_key(fields)

    successes = 0

    try:

        with _connect(database_path) as connection:

            for recipient in recipients:

                if _already_sent(
                    connection,
                    key,
                    recipient
                ):

                    logger.info(
                        "Skipping previously notified recipient."
                    )

                    successes += 1
                    continue

                delivered = False

                for attempt in range(max(1, retries)):

                    try:

                        message = _message(
                            sender,
                            recipient,
                            fields
                        )

                        with smtplib.SMTP_SSL(
                            SMTP_HOST,
                            SMTP_PORT,
                            timeout=30,
                            context=ssl.create_default_context()
                        ) as server:

                            server.login(
                                sender,
                                password
                            )

                            server.send_message(message)

                        _record_sent(
                            connection,
                            key,
                            recipient
                        )

                        delivered = True
                        successes += 1

                        logger.info(
                            "Job alert sent successfully to one recipient."
                        )

                        break

                    except smtplib.SMTPAuthenticationError:

                        logger.error(
                            "Gmail rejected authentication. "
                            "Check sender/App Password and Google account setup."
                        )

                        return False

                    except (
                        smtplib.SMTPException,
                        OSError
                    ) as exc:

                        if attempt + 1 >= max(1, retries):

                            logger.error(
                                "Email delivery failed after %d attempt(s) (%s).",
                                attempt + 1,
                                type(exc).__name__
                            )

                        else:

                            delay = min(
                                2 ** attempt,
                                8
                            )

                            logger.warning(
                                "Temporary SMTP failure (%s); "
                                "retrying in %d second(s).",
                                type(exc).__name__,
                                delay
                            )

                            time.sleep(delay)

                if not delivered:
                    continue

    except (
        sqlite3.Error,
        OSError
    ) as exc:

        logger.error(
            "Notification ledger/database error (%s).",
            type(exc).__name__
        )

        return False

    return successes == len(recipients)


def unsubscribe(
    address,
    *,
    recipients_path=RECIPIENTS_PATH
):
    """
    Remove one address from local recipients.txt.
    This does not edit the GitHub secret.
    """

    address = address.strip()

    if not _valid_address(address):
        return False

    path = Path(recipients_path)

    try:

        lines = path.read_text(
            encoding="utf-8-sig"
        ).splitlines()

    except OSError:

        return False

    kept = [
        line
        for line in lines
        if line.strip().casefold() != address.casefold()
    ]

    if len(kept) == len(lines):
        return False

    path.write_text(
        "\n".join(kept) + ("\n" if kept else ""),
        encoding="utf-8"
    )

    logger.info(
        "A recipient unsubscribed from the local list."
    )

    return True


def _main():

    parser = argparse.ArgumentParser(
        description="Code Unnati email notification tools"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    unsub = subparsers.add_parser(
        "unsubscribe",
        help="remove an address from local recipients.txt"
    )

    unsub.add_argument("email")

    args = parser.parse_args()

    if unsubscribe(args.email):

        print(
            "Address removed from local recipients.txt."
        )

        return 0

    print(
        "Address was invalid or not found in recipients.txt."
    )

    return 1


if __name__ == "__main__":

    raise SystemExit(_main())
