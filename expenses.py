from typing import Optional, Tuple
import shutil
import uuid
import socket
from datetime import datetime
import os
import subprocess
import ssl
from email.message import EmailMessage
import pandas as pd
try:
    import certifi
except Exception:
    certifi = None


def get_password_from_keychain(service: str, account: str) -> Optional[str]:
    try:
        proc = subprocess.run([
            "security",
            "find-generic-password",
            "-s",
            service,
            "-a",
            account,
            "-w",
        ], capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            return proc.stdout.strip()
        return None
    except FileNotFoundError:
        return None


def send_via_smtp(to_addr: str, subject: str, body: str) -> Tuple[bool, str]:
    host = os.environ.get("EMAIL_SMTP")
    port = int(os.environ.get("EMAIL_SMTP_PORT", "0") or 0)
    user = os.environ.get("EMAIL_USER")
    password = os.environ.get("EMAIL_PASS")
    from_addr = os.environ.get("EMAIL_FROM") or user

    if not password and user:
        service = os.environ.get("EMAIL_KEYCHAIN_SERVICE", "simple_py_email")
        try:
            password = get_password_from_keychain(service, user)
        except Exception:
            password = None

    if not host or not user or not password:
        return False, "SMTP credentials not configured (EMAIL_SMTP, EMAIL_USER, EMAIL_PASS or keychain)"

    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        if certifi:
            context = ssl.create_default_context(cafile=certifi.where())
        else:
            context = ssl.create_default_context()

        if port == 465:
            import smtplib
            with smtplib.SMTP_SSL(host, port, context=context) as server:
                server.login(user, password)
                server.send_message(msg)
        else:
            import smtplib
            with smtplib.SMTP(host, port or 587, timeout=30) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(user, password)
                server.send_message(msg)
        return True, "sent via smtp"
    except Exception as e:
        return False, f"smtp error: {e}"


def send_via_sendmail(to_addr: str, subject: str, body: str) -> Tuple[bool, str]:
    sendmail = shutil.which("sendmail")
    if not sendmail:
        return False, "sendmail not found"
    msg_id = f"<{uuid.uuid4()}@{socket.gethostname()}>"
    headers = [
        f"From: {os.environ.get('EMAIL_FROM', 'no-reply')}",
        f"To: {to_addr}",
        f"Subject: {subject}",
        f"Message-ID: {msg_id}",
        f"Date: {datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S +0000')}",
    ]

    msg = "\n".join(headers) + "\n\n" + body + "\n"

    proc = subprocess.Popen([sendmail, "-t", "-i"], stdin=subprocess.PIPE)
    try:
        proc.communicate(msg.encode("utf-8"), timeout=15)
        exit_code = proc.returncode
        try:
            os.makedirs("logs", exist_ok=True)
            logfile = os.path.join("logs", "email.log")
            with open(logfile, "a", encoding="utf-8") as fh:
                fh.write("---\n")
                fh.write(f"timestamp: {datetime.utcnow().isoformat()}Z\n")
                fh.write(f"to: {to_addr}\n")
                fh.write(f"subject: {subject}\n")
                fh.write(f"message-id: {msg_id}\n")
                fh.write("headers:\n")
                for h in headers:
                    fh.write(h + "\n")
                fh.write("body:\n")
                fh.write(body + "\n")
                fh.write(f"sendmail_exit: {exit_code}\n")
        except Exception:
            pass

        return (exit_code == 0, f"sendmail exit {exit_code}; message-id {msg_id}")
    except Exception as e:
        return False, f"sendmail error: {e}"


def compute_total(df: pd.DataFrame) -> Tuple[Optional[str], float]:
    cols = {c.lower(): c for c in df.columns}
    amount_col = None
    for candidate in ("amount", "amt", "total"):
        if candidate in cols:
            amount_col = cols[candidate]
            break
    if amount_col is None:
        numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        if numeric_cols:
            amount_col = numeric_cols[0]
    if amount_col is None:
        return None, 0.0
    total = float(df[amount_col].sum())
    return amount_col, total


def load_dataframe_from_file(fileobj, filename: str) -> pd.DataFrame:
    lower = filename.lower()
    if lower.endswith(".xlsx") or lower.endswith(".xlsm") or lower.endswith(".xls"):
        return pd.read_excel(fileobj, engine="openpyxl")
    if lower.endswith(".csv"):
        return pd.read_csv(fileobj)
    try:
        return pd.read_excel(fileobj, engine="openpyxl")
    except Exception:
        fileobj.seek(0)
        return pd.read_csv(fileobj)
