from fastapi import FastAPI
from routers import gmail, outlook

app = FastAPI(
    title="Email Parser API",
    description="Hiring Automation- Gmail & Outlook email parser"
)

app.include_router(gmail.router)
app.include_router(outlook.router)

@app.get("/")
def root():
    return {
        "message": "Email Parser API is Running",
        "docs": "visit /docs for all available endpoints"
    }
