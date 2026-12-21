# Import operating-system helpers for environment variables.
import os
# Import regular-expression helpers for finding code blocks.
import re

# Load local settings from the .env file.
from dotenv import load_dotenv
# Import Ollama's Python client to contact the local model.
from ollama import Client

# Import the session-memory functions.
import memory
# Import the instructions sent to the model.
from prompts import SYSTEM_PROMPT
# Import the website folder and tool definitions and runner.
from tools import SITES_DIR, TOOL_SPECS, run_tool

# Load values from .env before reading environment variables.
load_dotenv()

# Read the selected model name, or use the default model.
MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:9b")
# Create an Ollama client using the configured server address.
client = Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
# Limit each agent task to ten model or tool steps.
MAX_STEPS = 10

# Find code blocks that smaller models may return instead of tool calls.
CODE_BLOCK = re.compile(r"```(html|css|javascript|js)\s*\n(.*?)```", re.S)
# Convert code-block language names into website filenames.
FALLBACK_NAMES = {"html": "index.html", "css": "style.css", "javascript": "script.js", "js": "script.js"}


# Send a chat request to the Ollama model.
def llm(messages, tools=None):
    # Ask Ollama to generate a reply using tools and a fixed context size.
    return client.chat(model=MODEL, messages=messages, tools=tools, think=False,
                       options={"num_ctx": 16384, "temperature": 0.4})


# Handle one website request for a conversation session.
def run_agent(session_id: str, user_text: str) -> dict:
    # Find the folder belonging to this session.
    site_dir = SITES_DIR / session_id
    # Create the session folder if it does not exist.
    site_dir.mkdir(parents=True, exist_ok=True)
    # Load this session's saved summary and recent messages.
    session = memory.load(session_id)

    # Start with the main website-building instructions.
    system = SYSTEM_PROMPT
    # Add an earlier-conversation summary when one exists.
    if session["summary"]:
        system += f"\n\nSummary of the conversation so far:\n{session['summary']}"
    # Tell the model which website files already exist.
    system += f"\n\nExisting files: {run_tool(site_dir, 'list_files', {})}"

    # Build the message list with instructions, history, and the new request.
    messages = [{"role": "system", "content": system}, *session["messages"],
                {"role": "user", "content": user_text}]
    # Track changed filenames and the final text reply.
    written, reply = set(), ""

    # Repeat the model/tool cycle up to ten times.
    for _ in range(MAX_STEPS):                      # agent loop
        # Ask the model for its next reply or tool call.
        message = llm(messages, TOOL_SPECS).message
        # Save the model reply in the conversation for the next step.
        messages.append(message)

        # Run this branch when the model has no tool calls.
        if not message.tool_calls:
            # Use the model's text as the reply, or use an empty string.
            reply = message.content or ""
            # Look for code blocks and save each supported block as a file.
            for lang, code in CODE_BLOCK.findall(reply):
                # Choose the filename matching the code block language.
                name = FALLBACK_NAMES[lang]
                # Write the code block into the website folder.
                run_tool(site_dir, "write_file", {"filename": name, "content": code})
                # Record that this file was changed.
                written.add(name)
            # Remove code blocks from the reply shown to the user.
            reply = CODE_BLOCK.sub("", reply).strip()
            # Stop the agent loop because no more tools are needed.
            break

        # Run every tool call requested by the model.
        for call in message.tool_calls:
            # Read the tool name and arguments from the model call.
            name, args = call.function.name, call.function.arguments
            # Execute the requested tool inside the session website folder.
            result = run_tool(site_dir, name, args)
            # Record a successfully written file.
            if name == "write_file" and result.startswith("Saved"):
                written.add(args["filename"])
            # Add the tool result to the conversation for the model.
            messages.append({"role": "tool", "tool_name": name, "content": result})

    # Provide a useful reply even if the model changed no files.
    reply = reply or ("Updated the website." if written else "No files were changed. Try rephrasing.")

    # Add only this request and final reply to the remembered conversation.
    session["messages"] += [{"role": "user", "content": user_text},
                            {"role": "assistant", "content": reply}]
    # Save the updated conversation to disk.
    memory.save(session_id, session)
    try:
        # Shorten old conversation history while keeping a summary.
        memory.compact(session, llm)
        # Save the compacted conversation to disk.
        memory.save(session_id, session)
    except Exception as exc:                        # summary failure must not fail the request
        # Report a summary error without crashing the website request.
        print(f"Summarization skipped: {exc}")

    # Return the reply and a sorted list of files that changed.
    return {"reply": reply, "files_changed": sorted(written)}
