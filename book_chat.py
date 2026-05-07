"""Conversational orchestrator for the book_writer pipeline.

A small REPL that talks to an LLM via OpenRouter and exposes file-editing +
bash + pipeline-run tools — the way Claude Code talks to your machine.

Usage
-----
    python book_chat.py                 # interactive chat
    python book_chat.py --auto          # don't prompt before destructive tools
    python book_chat.py --model openai/gpt-5.2
    python book_chat.py "summarise the pipeline and propose 3 cost cuts"

Tools the model can call
------------------------
    read_file(path)
    write_file(path, content)
    edit_file(path, old_string, new_string)
    list_dir(path)
    bash(command)
    run_pipeline_cmd(args)        # e.g. "generate --pdf foo.pdf --class 7 --chapter 3"

Reads run unconfirmed. Writes / edits / bash / pipeline runs prompt for [y/N]
unless --auto is set. Type "exit" or Ctrl-D to quit.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Reuse the .env loader and OpenRouter URL from run_pipeline.
sys.path.insert(0, str(ROOT))
from run_pipeline import _load_dotenv, OPENROUTER_URL  # noqa: E402

_load_dotenv(ROOT / ".env")


# ---------- model + system prompt ----------

DEFAULT_MODEL = os.environ.get("BOOK_CHAT_MODEL") or "openai/gpt-5.2"
MAX_TOKENS = 8000


def system_prompt() -> str:
    digest_parts: list[str] = []

    arch = ROOT / "ARCHITECTURE.md"
    if arch.exists():
        digest_parts.append(f"## ARCHITECTURE.md\n\n{arch.read_text(encoding='utf-8')[:8000]}")

    cfg = ROOT / "pipeline_config.json"
    if cfg.exists():
        digest_parts.append(f"## pipeline_config.json\n\n```json\n{cfg.read_text(encoding='utf-8')[:4000]}\n```")

    digest = "\n\n".join(digest_parts) if digest_parts else "(no project docs found)"

    return f"""You are the conversational orchestrator for a textbook-authoring pipeline at {ROOT}.

You can read and edit files, run bash commands, and invoke the pipeline driver
(`run_pipeline.py`). Use the tools rather than describing what you would do.

Working principles:
- Prefer Edit over Write for existing files. Read a file before editing it.
- Be concise. State what you changed; do not narrate every step.
- For destructive actions (writes, edits, bash, pipeline runs), the harness may
  prompt the user for confirmation. Make the action obvious from your message
  before you call the tool.
- When the user asks something open-ended, ask one clarifying question only
  if the answer materially changes the plan.

Project context follows.

{digest}
"""


# ---------- tool definitions (OpenAI-compatible) ----------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a UTF-8 text file from the project. Returns the full contents.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "absolute or project-relative path"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create a new file or overwrite an existing one. Destructive — confirms with the user unless auto mode.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace the first occurrence of old_string with new_string in path. old_string must match exactly. Destructive.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_string": {"type": "string"},
                    "new_string": {"type": "string"},
                },
                "required": ["path", "old_string", "new_string"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List entries in a directory (one per line, trailing slash for dirs).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Run a shell command in the project root. Returns stdout+stderr (truncated to 8000 chars).",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_pipeline_cmd",
            "description": "Invoke run_pipeline.py with the given argument string, e.g. 'generate --pdf subjects/math/corpus/eemm107.pdf --class 7 --chapter 7' or 'status <run_id>'.",
            "parameters": {
                "type": "object",
                "properties": {"args": {"type": "string"}},
                "required": ["args"],
            },
        },
    },
]


# ---------- tool implementations ----------

def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else (ROOT / p)


def t_read_file(path: str) -> str:
    p = _resolve(path)
    if not p.exists():
        return f"ERROR: not found: {p}"
    if p.is_dir():
        return f"ERROR: is a directory: {p}"
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"ERROR: not utf-8 text: {p}"
    if len(text) > 60000:
        return text[:60000] + f"\n\n[truncated — file has {len(text)} chars total]"
    return text


def t_write_file(path: str, content: str) -> str:
    p = _resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    existed = p.exists()
    p.write_text(content, encoding="utf-8")
    return f"{'overwrote' if existed else 'wrote'} {p} ({len(content)} chars)"


def t_edit_file(path: str, old_string: str, new_string: str) -> str:
    p = _resolve(path)
    if not p.exists():
        return f"ERROR: not found: {p}"
    text = p.read_text(encoding="utf-8")
    count = text.count(old_string)
    if count == 0:
        return f"ERROR: old_string not found in {p}"
    if count > 1:
        return f"ERROR: old_string is not unique ({count} matches). Provide more context."
    p.write_text(text.replace(old_string, new_string, 1), encoding="utf-8")
    return f"edited {p} (1 replacement)"


def t_list_dir(path: str) -> str:
    p = _resolve(path)
    if not p.exists():
        return f"ERROR: not found: {p}"
    if not p.is_dir():
        return f"ERROR: not a directory: {p}"
    entries = []
    for c in sorted(p.iterdir()):
        entries.append(c.name + ("/" if c.is_dir() else ""))
    return "\n".join(entries) if entries else "(empty)"


def t_bash(command: str) -> str:
    try:
        result = subprocess.run(
            command, shell=True, cwd=str(ROOT),
            capture_output=True, text=True, timeout=300,
        )
    except subprocess.TimeoutExpired:
        return "ERROR: command timed out after 300s"
    out = (result.stdout or "") + (("\n[stderr]\n" + result.stderr) if result.stderr else "")
    out = f"[exit {result.returncode}]\n{out}"
    return out[:8000] + ("\n[truncated]" if len(out) > 8000 else "")


def t_run_pipeline_cmd(args: str) -> str:
    cmd = f'"{sys.executable}" run_pipeline.py {args}'
    return t_bash(cmd)


TOOL_FNS = {
    "read_file": t_read_file,
    "write_file": t_write_file,
    "edit_file": t_edit_file,
    "list_dir": t_list_dir,
    "bash": t_bash,
    "run_pipeline_cmd": t_run_pipeline_cmd,
}

DESTRUCTIVE = {"write_file", "edit_file", "bash", "run_pipeline_cmd"}


# ---------- OpenRouter call (with tool support) ----------

def call_chat(model: str, messages: list[dict], tools: list[dict]) -> dict:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise SystemExit("OPENROUTER_API_KEY not set in .env")
    body = {
        "model": model,
        "messages": messages,
        "tools": tools,
        "tool_choice": "auto",
        "max_tokens": MAX_TOKENS,
        "temperature": 0.3,
    }
    req = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://singularity-learn.com",
            "X-Title": "book_writer chat",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenRouter HTTP {e.code}: {err[:600]}")
    return payload["choices"][0]["message"]


# ---------- confirmation ----------

def confirm(tool: str, args: dict, auto: bool) -> bool:
    if auto or tool not in DESTRUCTIVE:
        return True
    print(f"\n  ⚠ tool: {tool}")
    for k, v in args.items():
        s = v if isinstance(v, str) else json.dumps(v)
        if len(s) > 400:
            s = s[:400] + f"... [{len(s)} chars total]"
        print(f"      {k}: {s}")
    ans = input("  proceed? [y/N] ").strip().lower()
    return ans in ("y", "yes")


# ---------- main loop ----------

def chat_loop(model: str, auto: bool, initial_user: str | None) -> None:
    messages: list[dict] = [{"role": "system", "content": system_prompt()}]
    print(f"book_chat — model: {model}{'  (auto)' if auto else ''}")
    print("type your request. Ctrl-D / 'exit' to quit.\n")

    pending_user = initial_user

    while True:
        if pending_user is None:
            try:
                user = input("you > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return
            if user.lower() in ("exit", "quit"):
                return
            if not user:
                continue
        else:
            user = pending_user
            pending_user = None
            print(f"you > {user}")

        messages.append({"role": "user", "content": user})

        # tool-use inner loop: keep calling model + executing tools until it
        # returns a final assistant message with no tool_calls.
        while True:
            try:
                msg = call_chat(model, messages, TOOLS)
            except RuntimeError as e:
                print(f"\n✗ chat call failed: {e}\n", file=sys.stderr)
                # drop the unanswered user turn so the conversation stays valid
                messages.pop()
                break

            tool_calls = msg.get("tool_calls") or []
            content = msg.get("content") or ""

            # Record assistant turn (must include both content and tool_calls
            # exactly as returned, so the next request stays well-formed).
            assistant_turn = {"role": "assistant", "content": content}
            if tool_calls:
                assistant_turn["tool_calls"] = tool_calls
            messages.append(assistant_turn)

            if not tool_calls:
                if content:
                    print(f"\n{content}\n")
                break

            # execute every tool call the model requested
            for tc in tool_calls:
                fn_name = tc["function"]["name"]
                raw_args = tc["function"].get("arguments") or "{}"
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                except json.JSONDecodeError:
                    args = {}

                print(f"\n  → {fn_name}({', '.join(f'{k}=…' for k in args)})")

                if not confirm(fn_name, args, auto):
                    result = "ABORTED by user"
                else:
                    fn = TOOL_FNS.get(fn_name)
                    if fn is None:
                        result = f"ERROR: unknown tool {fn_name}"
                    else:
                        try:
                            result = fn(**args)
                        except TypeError as e:
                            result = f"ERROR: bad arguments: {e}"
                        except Exception as e:
                            result = f"ERROR: {type(e).__name__}: {e}"

                preview = result if len(result) < 300 else result[:300] + "…"
                print(f"  ← {preview}")

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "name": fn_name,
                    "content": result,
                })
            # loop: send tool results back to the model


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="book_chat",
        description="Conversational orchestrator for the book_writer pipeline.")
    p.add_argument("--model", default=DEFAULT_MODEL,
                   help=f"OpenRouter model id (default: {DEFAULT_MODEL})")
    p.add_argument("--auto", action="store_true",
                   help="skip confirmation on destructive tools")
    p.add_argument("prompt", nargs="*",
                   help="optional first message; otherwise interactive")
    args = p.parse_args(argv)

    initial = " ".join(args.prompt) if args.prompt else None
    try:
        chat_loop(args.model, args.auto, initial)
    except KeyboardInterrupt:
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
