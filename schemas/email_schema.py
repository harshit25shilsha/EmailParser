from pydantic import BaseModel
from typing import List, Optional

class Attachment(BaseModel):
    filename: str
    saved_at: str

class EmailSchema(BaseModel):
    id: str
    subject: Optional[str] = "(No Subject)"
    sender: Optional[str] = ""
    recipient: Optional[str] = ""
    date: Optional[str] = ""
    body: Optional[str] = ""
    attachments: List[Attachment] = []

class EmailResponse(BaseModel):
    provider: str
    total: int
    emails: List[EmailSchema]

class MonitorStatus(BaseModel):
    provider: str
    is_running: bool
    interval_mins: int
    last_check: Optional[str] = None

class MessageResponse(BaseModel):
    message: str
