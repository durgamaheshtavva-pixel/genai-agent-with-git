"""
Sandboxed local file reading tool. Restricts access to a designated
workspace directory to prevent path traversal / arbitrary file reads.
"""
import os

WORKSPACE_DIR = os.path.abspath(os.getenv("AGENT_WORKSPACE_DIR", "./workspace"))
os.makedirs(WORKSPACE_DIR, exist_ok=True)

MAX_READ_CHARS = 10_000


def read_file(path: str) -> str:
    """
    Read a text file from within the sandboxed workspace directory.
    Rejects any path that resolves outside of WORKSPACE_DIR.
    """
    target = os.path.abspath(os.path.join(WORKSPACE_DIR, path))
    if not target.startswith(WORKSPACE_DIR):
        return "Error: access outside the workspace directory is not allowed."
    if not os.path.isfile(target):
        return f"Error: file not found: {path}"
    try:
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            content = f.read(MAX_READ_CHARS)
        return content
    except Exception as e:  # noqa: BLE001
        return f"Error reading file '{path}': {e}"


def list_files(subdir: str = ".") -> str:
    """List files within a subdirectory of the sandboxed workspace."""
    target = os.path.abspath(os.path.join(WORKSPACE_DIR, subdir))
    if not target.startswith(WORKSPACE_DIR):
        return "Error: access outside the workspace directory is not allowed."
    if not os.path.isdir(target):
        return f"Error: directory not found: {subdir}"
    entries = os.listdir(target)
    return "\n".join(entries) if entries else "(empty directory)"
