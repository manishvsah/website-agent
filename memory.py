# Import JSON support for reading and writing session files.
import json
# Import pathlib for building file and folder paths.
from pathlib import Path

# Import the instructions used to summarize conversation history.
from prompts import SUMMARY_PROMPT

# Point to the folder that stores saved conversation sessions.
SESSIONS_DIR = Path(__file__).parent / "sessions"
# Summarize when a session has more than eight messages.
MAX_MESSAGES = 8
# Keep the newest four messages unchanged after compacting.
KEEP_RECENT = 4


# Load one session from its JSON file.
def load(session_id: str) -> dict:
    # Build the JSON file path for this session ID.
    path = SESSIONS_DIR / f"{session_id}.json"
    # Return the saved session when it exists.
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    # Return a blank session for a first-time conversation.
    return {"summary": "", "messages": []}


# Save one session to its JSON file.
def save(session_id: str, session: dict) -> None:
    # Create the sessions folder if it is missing.
    SESSIONS_DIR.mkdir(exist_ok=True)
    # Build the JSON file path for this session ID.
    path = SESSIONS_DIR / f"{session_id}.json"
    # Write formatted JSON with UTF-8 text encoding.
    path.write_text(json.dumps(session, indent=2), encoding="utf-8")


# Combine older messages into a rolling summary.
def compact(session: dict, llm) -> None:
    # Explain what this function does in simple terms.
    """Fold older messages into a rolling summary."""
    # Skip summarizing if the history is still short enough.
    if len(session["messages"]) <= MAX_MESSAGES:
        return
    # Select only the older messages that should be summarized.
    old = session["messages"][:-KEEP_RECENT]
    # Join the older messages into one readable conversation transcript.
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in old)
    # Ask the model to produce an updated summary.
    response = llm([
        # Give the model the summary-writing instructions.
        {"role": "system", "content": SUMMARY_PROMPT},
        # Include the old summary and newly selected messages.
        {"role": "user", "content": f"Previous summary:\n{session['summary']}\n\nNew messages:\n{transcript}"},
    ])
    # Store the model's cleaned-up summary text.
    session["summary"] = response.message.content.strip()
    # Keep only the newest messages as full conversation history.
    session["messages"] = session["messages"][-KEEP_RECENT:]
