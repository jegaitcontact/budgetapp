from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import os
from expenses import load_dataframe_from_file, compute_total, send_via_smtp, send_via_sendmail

app = FastAPI(title="Expenses Analyzer API")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    threshold: Optional[float] = Form(None),
    send_email: Optional[bool] = Form(False),
):
    """Upload an Excel/CSV file and compute the total. Optionally send an alert email if over threshold.

    - `file`: uploaded spreadsheet (xlsx/csv)
    - `threshold`: override ALERT_THRESHOLD (if not provided, use env ALERT_THRESHOLD or 50)
    - `send_email`: if true and total > threshold, attempt to send email
    """
    contents = await file.read()
    try:
        # Use a BytesIO wrapper so pandas can read the in-memory content
        import io

        bio = io.BytesIO(contents)
        df = load_dataframe_from_file(bio, file.filename)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse uploaded file: {e}")

    amount_col, total = compute_total(df)
    if amount_col is None:
        return JSONResponse(status_code=400, content={"error": "No numeric amount column found"})

    thr = float(threshold) if threshold is not None else float(os.environ.get("ALERT_THRESHOLD", "50"))
    exceeded = total > thr

    result = {
        "filename": file.filename,
        "amount_column": amount_col,
        "total": total,
        "threshold": thr,
        "exceeded": exceeded,
    }

    if send_email and exceeded:
        if os.environ.get("DRY_RUN"):
            result["email"] = {"sent": False, "info": "DRY_RUN active: would send email"}
        else:
            to_addr = os.environ.get("ALERT_TO", "jega.itcontact@gmail.com")
            subject = f"Alert: total expenses {total} exceeds {thr}"
            body = f"The total amount in your spreadsheet is {total}, which exceeds the threshold of {thr}."

            # try SMTP first
            ok, info = send_via_smtp(to_addr, subject, body)
            if ok:
                result["email"] = {"sent": True, "method": "smtp", "info": info}
            else:
                # fallback to sendmail
                ok2, info2 = send_via_sendmail(to_addr, subject, body)
                result["email"] = {"sent": ok2, "method": ("sendmail" if ok2 else "none"), "info": info + "; " + info2}

    return result
