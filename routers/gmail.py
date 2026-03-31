#routers/gmail.py

import threading, time
from fastapi import APIRouter, HTTPException,Query

from schemas.email_schema import EmailResponse, MonitorStatus, MessageResponse

from services import gmail_service


router = APIRouter(prefix="/gmail", tags=["Gmail"])

# monitor state  

_monitor_thread = None
_monitor_running = False
_last_check = None
POLL_INTERVAL = 600


# AUTH
@router.get("/auth", response_model=MessageResponse)
def authenticate():
    try:
        gmail_service.get_service()
        return {"message": "GmailAuthenticated successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    

# Fetch Emails
@router.get("/emails",response_model=EmailResponse)
def get_emails(limit: int = Query(default=50, le= 500)):
    if not gmail_service.is_authenticated():
        raise HTTPException(status_code=401, detail="Not authenticated. Call /gmail/auth first.")
    try:
        emails = gmail_service.fetch_emails(max_results=limit)
        return {"provider": "gmail", "total": len(emails), "emails": emails}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
# New Emails only
@router.get("/emails/new",response_model=EmailResponse)
def get_new_emails():
    if not gmail_service.is_authenticated():
        raise HTTPException(status_code = 401, detail="Not Authenticated. Call /gmail/auth first.")
    try:
        emails = gmail_service.fetch_emails(only_new=True)
        return {"provider": "gmail", "total": len(emails), "emails": emails}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
# Monitor

def monitor_loop():
    global _monitor_running, _last_check
    while _monitor_running:
        try:
            _last_check = time.strftime("%Y-%m-%d %H:%M:%S")
            gmail_service.fetch_emails(only_new=True)
            print(f"[Gmail Monitor] checked at {_last_check}")
        except Exception as e:
            print(f"[Gmail Monitor] error: {e}")
        time.sleep(POLL_INTERVAL)


@router.post("/monitor/start",response_model=MessageResponse)
def start_monitor():
    global _monitor_thread, _monitor_running
    if _monitor_running:
        return {"message": "Monitor already running"}
    _monitor_running = True
    _monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
    _monitor_thread.start()
    return {"message":"Gmail monitor started- checking every {POLL_INTERVAL//60} minutes"}
    


@router.post("/monitor/stop", response_model=MessageResponse)
def stop_monitor():
    global _monitor_running
    _monitor_running = False
    return {"message": " Gmail monitor stopped"}

@router.get("/monitor/status", response_model=MonitorStatus)
def monitor_status():
    return {
        "provider":      "gmail",
        "is_running":    _monitor_running,
        "interval_mins": POLL_INTERVAL // 60,
        "last_check":    _last_check
    }