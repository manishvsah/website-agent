# Import Path so file and folder locations are handled safely.
from pathlib import Path

# Point to the folder that contains all generated websites.
SITES_DIR = Path(__file__).parent / "sites"
# Allow the model to change only these three website filenames.
ALLOWED = {"index.html", "style.css", "script.js"}


def _spec(name, description, params):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object",
                       "properties": {p: {"type": "string"} for p in params},
                       "required": params}}}


TOOL_SPECS = [
    _spec("write_file", "Create or overwrite a website file", ["filename", "content"]),
    _spec("read_file", "Read an existing website file", ["filename"]),
    _spec("list_files", "List the files of the current website", []),
]


# Execute one tool request and return a text result to the model.
def run_tool(site_dir: Path, name: str, args: dict) -> str:
    # Explain that text errors let the model retry or correct itself.
    """Execute a tool call. Errors are returned as text so the model can retry."""
    # Handle list_files by sorting allowed filenames in the folder.
    if name == "list_files":
        return ", ".join(sorted(p.name for p in site_dir.glob("*") if p.name in ALLOWED)) or "no files yet"

    # Read the requested filename, or use an empty string if missing.
    filename = args.get("filename", "")
    # Reject unknown filenames to prevent path-traversal access.
    if filename not in ALLOWED:
        return f"Error: filename must be one of {sorted(ALLOWED)}"
    # Build the full path to the requested file.
    path = site_dir / filename

    # Read and return the file when read_file is requested.
    if name == "read_file":
        return path.read_text(encoding="utf-8") if path.exists() else "Error: file does not exist"
    # Write a file when write_file is requested.
    if name == "write_file":
        # Read the new file content from the tool arguments.
        content = args.get("content")
        # Reject missing or blank content.
        if not isinstance(content, str) or not content.strip():
            return "Error: content is empty"
        # Write the content to the selected website file.
        path.write_text(content, encoding="utf-8")
        # Confirm that the file was saved.
        return f"Saved {filename}"
    # Report an error for any unsupported tool name.
    return f"Error: unknown tool {name}"
