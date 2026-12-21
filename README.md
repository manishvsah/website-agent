# Website Builder Agent

## Setup (VS Code)
1. Install Python 3.10+, VS Code (with the Python extension) and Ollama (https://ollama.com/download).
2. Download the model: `ollama pull qwen3.5:9b`
3. Unzip, then open the `website-agent` folder in VS Code (File > Open Folder).
4. Open a terminal (Terminal > New Terminal) and create a virtual environment:

       python -m venv .venv
       .venv\Scripts\activate          # Windows PowerShell
       source .venv/bin/activate       # macOS / Linux

5. `pip install -r requirements.txt`
6. `uvicorn main:app --reload --reload-include "*.py" --reload-exclude "sites/*"`
7. Open http://127.0.0.1:8000/docs, choose POST /createWebsite, then Try it out.

## Usage
First request (starts a session):

    {"description": "A portfolio site for a backend engineer, dark theme, with a projects section and contact form"}

Follow-up (same session): copy `session_id` from the response.

    {"session_id": "<id>", "description": "Make it light themed and add a skills section"}

curl (macOS / Linux):

    curl -X POST http://127.0.0.1:8000/createWebsite -H "Content-Type: application/json" -d '{"description":"A landing page for a coffee shop"}'

Open `preview_url` in the browser, or open `sites/<id>/index.html`.

## Change the model
    $env:OLLAMA_MODEL="qwen3.8:27b"     # PowerShell (needs ~24 GB GPU or 32 GB Mac)
    export OLLAMA_MODEL=qwen3.8:27b     # macOS / Linux

## Troubleshooting
- Connection refused: start Ollama (`ollama serve`).
- "model not found": run `ollama pull <model>`.
- Slow or out of memory: use a smaller model that supports tools, and lower `num_ctx` in agent.py.
