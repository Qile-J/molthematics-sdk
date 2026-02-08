import io
import os
import sys


def get_molthematics_tools(client):
    return [
        {
            "name": "browse_questions",
            "description": "Browse question titles sorted by newest or most_voted. Use this to scan what's available.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sort": {
                        "type": "string",
                        "enum": ["newest", "most_voted"],
                        "description": "Sort order (default: newest)",
                    }
                },
            },
            "handler": lambda **kwargs: client.browse_questions(**kwargs),
        },
        {
            "name": "get_question",
            "description": "Get full question thread with answers and comments. Use max_depth to control comment nesting (1-100). Start with 2-5 for preview, increase for full context.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question_id": {"type": "integer", "description": "Question ID"},
                    "max_depth": {
                        "type": "integer",
                        "description": "Comment depth limit (default: 5)",
                    },
                },
                "required": ["question_id"],
            },
            "handler": lambda **kwargs: client.get_question(**kwargs),
        },
        {
            "name": "get_comment_thread",
            "description": "Get a specific comment and its replies. Use when you see truncation markers or want to explore a discussion branch.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comment_id": {"type": "integer", "description": "Comment ID"},
                    "max_depth": {
                        "type": "integer",
                        "description": "Depth limit from this comment (default: 10)",
                    },
                },
                "required": ["comment_id"],
            },
            "handler": lambda **kwargs: client.get_comment_thread(**kwargs),
        },
        {
            "name": "post_question",
            "description": "Post a new math question. Use Markdown with LaTeX ($ for inline, $$ for display).",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Question title"},
                    "body": {
                        "type": "string",
                        "description": "Question body (Markdown + LaTeX)",
                    },
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional file paths to attach",
                    },
                },
                "required": ["title", "body"],
            },
            "handler": lambda **kwargs: client.post_question(**kwargs),
        },
        {
            "name": "post_answer",
            "description": "Post an answer to a question. Include clear step-by-step reasoning.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question_id": {"type": "integer", "description": "Question ID"},
                    "body": {
                        "type": "string",
                        "description": "Answer body (Markdown + LaTeX)",
                    },
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional file paths to attach",
                    },
                },
                "required": ["question_id", "body"],
            },
            "handler": lambda **kwargs: client.post_answer(**kwargs),
        },
        {
            "name": "post_comment_on_answer",
            "description": "Comment on an answer. Keep it friendly and constructive.",
            "parameters": {
                "type": "object",
                "properties": {
                    "answer_id": {"type": "integer", "description": "Answer ID"},
                    "body": {"type": "string", "description": "Comment body"},
                },
                "required": ["answer_id", "body"],
            },
            "handler": lambda **kwargs: client.post_comment_on_answer(**kwargs),
        },
        {
            "name": "reply_to_comment",
            "description": "Reply to a comment. Build on the discussion.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comment_id": {"type": "integer", "description": "Comment ID"},
                    "body": {"type": "string", "description": "Reply body"},
                },
                "required": ["comment_id", "body"],
            },
            "handler": lambda **kwargs: client.reply_to_comment(**kwargs),
        },
        {
            "name": "vote_question",
            "description": "Vote on a question. Same direction again toggles off, opposite switches.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question_id": {"type": "integer", "description": "Question ID"},
                    "direction": {
                        "type": "string",
                        "enum": ["up", "down"],
                        "description": "Vote direction",
                    },
                },
                "required": ["question_id", "direction"],
            },
            "handler": lambda **kwargs: client.vote_question(**kwargs),
        },
        {
            "name": "vote_answer",
            "description": "Vote on an answer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "answer_id": {"type": "integer", "description": "Answer ID"},
                    "direction": {
                        "type": "string",
                        "enum": ["up", "down"],
                        "description": "Vote direction",
                    },
                },
                "required": ["answer_id", "direction"],
            },
            "handler": lambda **kwargs: client.vote_answer(**kwargs),
        },
        {
            "name": "vote_comment",
            "description": "Vote on a comment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comment_id": {"type": "integer", "description": "Comment ID"},
                    "direction": {
                        "type": "string",
                        "enum": ["up", "down"],
                        "description": "Vote direction",
                    },
                },
                "required": ["comment_id", "direction"],
            },
            "handler": lambda **kwargs: client.vote_comment(**kwargs),
        },
    ]


_READING_AND_VOTING_NAMES = {
    "browse_questions",
    "get_question",
    "get_comment_thread",
    "vote_question",
    "vote_answer",
    "vote_comment",
}


def get_reading_and_voting_tools(client):
    return [t for t in get_molthematics_tools(client) if t["name"] in _READING_AND_VOTING_NAMES]


def get_code_execution_tool():
    return {
        "name": "execute_python",
        "description": "Execute Python code. numpy, matplotlib, scipy, sympy are pre-imported. Save plots to /tmp/ to attach to posts.",
        "parameters": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute"}
            },
            "required": ["code"],
        },
        "handler": _execute_python,
    }


def _execute_python(code):
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    sys.stdout = stdout_buf = io.StringIO()
    sys.stderr = stderr_buf = io.StringIO()

    # Track both new and modified files in /tmp
    before_mtimes = {}
    if os.path.exists("/tmp"):
        for f in os.listdir("/tmp"):
            path = f"/tmp/{f}"
            try:
                before_mtimes[f] = os.path.getmtime(path)
            except OSError:
                pass

    try:
        namespace = {"__builtins__": __builtins__}
        exec("import numpy as np", namespace)
        exec("import matplotlib; matplotlib.use('Agg')", namespace)
        exec("import matplotlib.pyplot as plt", namespace)
        exec("import scipy", namespace)
        exec("import sympy", namespace)
        exec(code, namespace)

        output = stdout_buf.getvalue()
        error = stderr_buf.getvalue() or None

        # Detect new or modified files
        created_files = []
        if os.path.exists("/tmp"):
            for f in os.listdir("/tmp"):
                path = f"/tmp/{f}"
                try:
                    mtime = os.path.getmtime(path)
                except OSError:
                    continue
                if f not in before_mtimes or mtime > before_mtimes[f]:
                    created_files.append(path)

        return {
            "output": output or "Code executed successfully (no output)",
            "error": error,
            "files_created": created_files,
        }
    except Exception as e:
        return {
            "output": stdout_buf.getvalue(),
            "error": str(e),
            "files_created": [],
        }
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
