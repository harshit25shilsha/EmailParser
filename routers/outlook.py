# routers/outlook.py
import threading, time
from fastapi import APIRouter, HTTPException, Query
from schemas.email_schema import EmailResponse, MonitorStatus, MessageResponse
from services import outlook_service

router = APIRouter(prefix="/outlook", tags=["Outlook"])

# Monitor state
_monitor_thread  = None
_monitor_running = False
_last_check      = None
POLL_INTERVAL    = 600


# ── Auth 
@router.get("/auth", response_model=MessageResponse)
def authenticate():
    try:
        outlook_service.get_access_token()
        return {"message": "Outlook authenticated successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Fetch Emails 
@router.get("/emails", response_model=EmailResponse)
def get_emails(limit: int = Query(default=50, le=500)):
    if not outlook_service.is_authenticated():
        raise HTTPException(status_code=401, detail="Not authenticated. Call /outlook/auth first.")
    try:
        emails = outlook_service.fetch_emails(max_results=limit)
        return {"provider": "outlook", "total": len(emails), "emails": emails}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── New Emails Only 
@router.get("/emails/new", response_model=EmailResponse)
def get_new_emails():
    if not outlook_service.is_authenticated():
        raise HTTPException(status_code=401, detail="Not authenticated. Call /outlook/auth first.")
    try:
        emails = outlook_service.fetch_emails(only_new=True)
        return {"provider": "outlook", "total": len(emails), "emails": emails}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Monitor 
def _monitor_loop():
    global _monitor_running, _last_check
    while _monitor_running:
        try:
            _last_check = time.strftime('%Y-%m-%d %H:%M:%S')
            outlook_service.fetch_emails(only_new=True)
            print(f"[Outlook Monitor] Checked at {_last_check}")
        except Exception as e:
            print(f"[Outlook Monitor] Error: {e}")
        time.sleep(POLL_INTERVAL)

@router.post("/monitor/start", response_model=MessageResponse)
def start_monitor():
    global _monitor_thread, _monitor_running
    if _monitor_running:
        return {"message": "Monitor is already running"}
    _monitor_running = True
    _monitor_thread  = threading.Thread(target=_monitor_loop, daemon=True)
    _monitor_thread.start()
    return {"message": f"Outlook monitor started — checking every {POLL_INTERVAL} minutes"}

@router.post("/monitor/stop", response_model=MessageResponse)
def stop_monitor():
    global _monitor_running
    _monitor_running = False
    return {"message": "Outlook monitor stopped"}

@router.get("/monitor/status", response_model=MonitorStatus)
def monitor_status():
    return {
        "provider":      "outlook",
        "is_running":    _monitor_running,
        "interval_mins": POLL_INTERVAL // 60,
        "last_check":    _last_check
    }