#!/usr/bin/env python3
"""Apply a TSH worker's original tool contract to Codex PreToolUse events."""

import json
import re
import shlex
import sys
from pathlib import Path


def read_command(command):
    """Recognize the individual read, grep and glob operations used by BA workers."""
    # Each argument must be a literal. Shell expansion and command composition
    # are unnecessary for a Read, Grep or Glob operation.
    literal = r"""(?:[\w/.:@+,=%-]+|'[^'\r\n]*'|"[^"$`\\\r\n]*")"""
    if not isinstance(command, str) or not re.fullmatch(rf"[ \t]*{literal}(?:[ \t]+{literal})*[ \t]*", command):
        return False
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    if not words:
        return False
    program, *args = words
    if program == "pwd":
        return not args
    if program == "pdftotext":
        while args and args[0].startswith("-"):
            option = args.pop(0)
            if option in {"-f", "-l"}:
                if not args or not args.pop(0).isdecimal():
                    return False
            elif option not in {"-layout", "-raw", "-nopgbrk"}:
                return False
        return len(args) == 2 and args[1] == "-"
    flags = {
        "cat": r"-[nbesv]+",
        "head": r"-n|-\d+",
        "tail": r"-n|-\d+",
        "ls": r"-[aAhl1dF]+",
        "rg": r"-[nilswFHUu]+|-g|-e|-A|-B|-C|-m|--files|--hidden|--no-config|--line-number|"
              r"--files-with-matches|--fixed-strings|--ignore-case|--glob|--max-count|--context|"
              r"--no-heading|--color=never",
    }
    if program not in flags:
        return False
    for arg in args:
        if arg == "--":
            break
        if arg.startswith("-") and not re.fullmatch(flags[program], arg):
            return False
    return True


def denial(event, policies):
    tool = event.get("tool_name", "")
    args = event.get("tool_input") or {}
    if tool in {"Agent", "spawn_agent"} and args.get("agent_type") in policies:
        if args.get("fork_turns") != "none":
            return 'TSH requires a fresh worker conversation. Dispatch with fork_turns="none".'
    role = event.get("agent_type")
    if role not in policies:
        return None
    policy = policies[role]
    allowed = policy["allow"]
    if not allowed:
        if tool in {"apply_patch", "Write", "Edit"} and {"Write", "Edit"}.intersection(policy["deny"]):
            return f"{role} has no Write or Edit tool under its TSH contract."
        return None
    if tool in allowed or tool == "view_image" and "Read" in allowed:
        return None
    if tool in {"web_search", "web_search_call"} and "WebSearch" in allowed:
        return None
    if tool in {"Bash", "exec_command"} and read_command(args.get("command", args.get("cmd"))):
        return None
    return f"{role} can use only {', '.join(allowed)}. Return requests for external context to the orchestrator."


def main():
    event = json.load(sys.stdin)
    if sys.argv[1:] == ["--change-reviewer"]:
        policies = {"change-reviewer": {"allow": [], "deny": ["Write", "Edit"]}}
    else:
        owner = sys.argv[1] + "--"
        roles = [event.get("agent_type", "")]
        if event.get("tool_name") in {"Agent", "spawn_agent"}:
            roles.append((event.get("tool_input") or {}).get("agent_type", ""))
        if not any(isinstance(role, str) and role.startswith(owner) for role in roles):
            return
        try:
            policies = json.loads(Path(__file__).with_name("worker-roles.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"Could not load the TSH worker policy: {error}", file=sys.stderr)
            sys.exit(2)
    reason = denial(event, policies)
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason,
        }}))


if __name__ == "__main__":
    main()
