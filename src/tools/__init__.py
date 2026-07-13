"""
Central tool registry. Each tool has:
  - a JSON schema (name, description, input_schema) shown to the LLM
  - a Python callable that executes it, keyed by name

Adding a new tool = add a schema entry + a registry entry.
"""
from .calculator import calculate
from .web_search import web_search
from .file_tools import read_file, list_files

TOOL_SCHEMAS = [
    {
        "name": "calculate",
        "description": (
            "Evaluate a basic arithmetic expression (+ - * / // % **, "
            "parentheses). Use this for any math instead of doing it "
            "yourself."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "The arithmetic expression to evaluate, e.g. '342 * 17'",
                }
            },
            "required": ["expression"],
        },
    },
    {
        "name": "web_search",
        "description": (
            "Search the web for current information, facts, or anything "
            "you're not certain about. Returns titles, snippets, and URLs."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"},
                "max_results": {
                    "type": "integer",
                    "description": "Max number of results to return (default 5)",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "read_file",
        "description": "Read a text file from the local sandboxed workspace directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path within the workspace"}
            },
            "required": ["path"],
        },
    },
    {
        "name": "list_files",
        "description": "List files in a subdirectory of the sandboxed workspace directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "subdir": {
                    "type": "string",
                    "description": "Relative subdirectory path (default '.')",
                }
            },
            "required": [],
        },
    },
]

TOOL_REGISTRY = {
    "calculate": lambda **kwargs: calculate(kwargs["expression"]),
    "web_search": lambda **kwargs: web_search(
        kwargs["query"], kwargs.get("max_results", 5)
    ),
    "read_file": lambda **kwargs: read_file(kwargs["path"]),
    "list_files": lambda **kwargs: list_files(kwargs.get("subdir", ".")),
}


def run_tool(name: str, tool_input: dict) -> str:
    """Execute a registered tool by name, returning its string result."""
    if name not in TOOL_REGISTRY:
        return f"Error: unknown tool '{name}'"
    try:
        return TOOL_REGISTRY[name](**tool_input)
    except Exception as e:  # noqa: BLE001
        return f"Error running tool '{name}': {e}"
