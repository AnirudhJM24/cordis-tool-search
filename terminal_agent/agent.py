"""The agent loop: DeepSeek does a task in workspace/ using tools it finds by searching.
GLM can rewrite this file (cli.py propose)."""
import json, os
from model import call_model, size
from tools import FOLDER, CONTEXT, fit, search, run_tool, all_tools_text

SEARCH_TOOL = {"type": "function", "function": {
    "name": "search_tools",
    "description": "Search the tool library. Returns matching tools and how to call them.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}}

USE_TOOL = {"type": "function", "function": {
    "name": "use_tool",
    "description": "Run a tool by name, e.g. name='read_file', args={'path': 'a.txt'}.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "args": {"type": "object"}},
                   "required": ["name"]}}}


def skill():
    with open(os.path.join(FOLDER, "skill.md"), encoding="utf-8") as f:
        return f.read()


def trim(messages, log):
    """Forget the oldest tool steps until the conversation fits in CONTEXT characters.
    The instructions, the task and the latest step are always kept."""
    while size(messages) > CONTEXT and sum(m["role"] == "assistant" for m in messages) > 1:
        del messages[2]  # oldest assistant step...
        while messages[2]["role"] == "tool":
            del messages[2]  # ...and its tool results
        log.append("(forgot the oldest step to stay under the context limit)")


def run_task(task, all_tools=False):
    """Run one task. Returns the final answer, a log of the steps,
    and how many characters of tool text the model was shown."""
    if all_tools:
        tool_text = fit(all_tools_text(), CONTEXT // 2)  # cut to half the context
        system = fit(skill()) + "\n\nTools (run them with use_tool):\n" + tool_text
        tools = [USE_TOOL]
        tool_chars = len(tool_text)
    else:
        system = fit(skill()) + "\n\nFind tools with search_tools, then run them with use_tool."
        tools = [SEARCH_TOOL, USE_TOOL]
        tool_chars = 0

    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    log = []

    for calls in range(1, 13):
        trim(messages, log)
        reply = call_model(messages, tools)
        if not reply.get("tool_calls"):
            return {"answer": reply.get("content") or "", "log": log, "tool_chars": tool_chars, "calls": calls}
        messages.append({"role": "assistant", "content": reply.get("content"), "tool_calls": reply["tool_calls"]})

        for call in reply["tool_calls"]:
            try:
                args = json.loads(call["function"]["arguments"] or "{}")
                tool_args = args.get("args") or {}
                if isinstance(tool_args, str):
                    tool_args = json.loads(tool_args)
            except json.JSONDecodeError:
                args, tool_args = {}, {}

            if call["function"]["name"] == "search_tools":
                found = search(args.get("query", ""))
                result = fit("\n".join(found)) or "No tools found. Try other words."
                tool_chars += len(result)
                log.append(f"search {args.get('query')!r} -> {[line.split('(')[0] for line in found]}")
            else:
                result = run_tool(args.get("name", ""), tool_args)
                log.append(f"use {args.get('name')} {tool_args} -> {result[:50]!r}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    return {"answer": "(ran out of steps)", "log": log, "tool_chars": tool_chars, "calls": calls}
