# Import a lock that prevents simultaneous website generations.
import threading
# Import a generator for creating unique session IDs.
import uuid
# Import Optional for fields that may contain no value.
from typing import Optional

# Import FastAPI classes for the web app and error responses.
from fastapi import FastAPI, HTTPException
# Import StaticFiles so generated website folders can be opened in a browser.
from fastapi.staticfiles import StaticFiles
# Import Pydantic classes for request data validation.
from pydantic import BaseModel, Field

# Import the function that builds or updates a website.
from agent import run_agent
# Import the folder that stores all generated websites.
from tools import SITES_DIR

# Create the FastAPI application and give it a title.
app = FastAPI(title="Website Builder Agent")
# Create the main websites folder if it does not exist.
SITES_DIR.mkdir(exist_ok=True)
# Make generated websites available through the /sites URL.
app.mount("/sites", StaticFiles(directory=SITES_DIR, html=True), name="sites")
# Allow only one local model generation at a time.
lock = threading.Lock()


# Define the expected fields for a website request.
class WebsiteRequest(BaseModel):
    # Require a description containing at least three characters.
    description: str = Field(min_length=3)
    # Accept an optional existing 32-character hexadecimal session ID.
    session_id: Optional[str] = Field(default=None, pattern=r"^[a-f0-9]{32}$")


# Register the POST endpoint at /createWebsite.
@app.post("/createWebsite")
# Handle a request and return the website session details.
def create_website(req: WebsiteRequest):
    # Reuse the supplied session ID or create a new one.
    session_id = req.session_id or uuid.uuid4().hex
    try:
        # Hold the lock while the local model generates the website.
        with lock:
            result = run_agent(session_id, req.description)
    except Exception as exc:
        # Return an HTTP 502 error if the agent fails.
        raise HTTPException(status_code=502, detail=f"Agent failed: {exc}")
    # Return the session ID, browser URL, folder path, and agent result.
    return {"session_id": session_id,
            "preview_url": f"http://127.0.0.1:8000/sites/{session_id}/",
            "folder": str(SITES_DIR / session_id), **result}
