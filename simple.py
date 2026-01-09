"""A small CLI wrapper that uses `expenses.py` helpers.

This file is kept for backward compatibility. Importing this module
will not execute analysis; call `main()` or run as a script.
"""

import sys
import os
import pandas as pd
from expenses import load_dataframe_from_file, compute_total, send_via_smtp, send_via_sendmail


def notify_if_over_threshold(df: pd.DataFrame, threshold: float = 50.0) -> None:
    amount_col, total = compute_total(df)
    if amount_col is None:
        print("No amount column found in the data; cannot compute total.")
        return
    print(df.head())
    print(f"Total amount ({amount_col}) = {total}")

    if total > threshold:
        to_addr = os.environ.get("ALERT_TO", "jega.1contact@gmail.com")
        subject = f"Alert: total expenses {total} exceeds {threshold}"
        body = f"The total amount in your spreadsheet is {total}, which exceeds the threshold of {threshold}."

        if os.environ.get("DRY_RUN"):
            print("DRY_RUN set: would send email:")
            print(subject)
            print(body)
            return

        if os.environ.get("SENDMAIL_ONLY") == "1":
            ok2, info2 = send_via_sendmail(to_addr, subject, body)
            if ok2:
                print("Email sent via sendmail:", info2)
            else:
                print("Failed to send email via sendmail:", info2)
            return

        ok, info = send_via_smtp(to_addr, subject, body)
        if ok:
            print("Email sent via SMTP:", info)
            return

        print("SMTP failed:", info, "— trying sendmail...")
        ok2, info2 = send_via_sendmail(to_addr, subject, body)
        if ok2:
            print("Email sent via sendmail:", info2)
        else:
            print("Failed to send email:", info2)
    else:
        print(f"Total {total} does not exceed threshold {threshold}; no email sent.")


def main():
    filename = os.environ.get("INPUT_FILE", "expenses_template.xlsx")
    try:
        with open(filename, "rb") as fh:
            df = load_dataframe_from_file(fh, filename)
    except FileNotFoundError:
        print(f"{filename} not found in current directory.")
        sys.exit(1)
    except Exception as e:
        print("Failed to read file:", e)
        sys.exit(1)

    notify_if_over_threshold(df, threshold=float(os.environ.get("ALERT_THRESHOLD", "50")))


if __name__ == "__main__":
    main()
