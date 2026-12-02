"""The agent. The model sees only two tools: search_tools and call_tool."""
import json, os, urllib.request
from search import search, load

MODEL = os.environ.get("CORDIS_BASE_MODEL", "dominant-inference/deepseek-v4.1-flash")

SEARCH_TOOL = {"type": "function", "function": {
    "name": "search_tools",
    "description": "Search the tool library. Returns matching tools.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}}

CALL_TOOL = {"type": "function", "function": {
    "name": "call_tool",
    "description": "Call a tool by its exact name.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "arguments": {"type": "object"}},
                   "required": ["name"]}}}


def call_model(messages, tools=None, model=MODEL):
    """Send messages to the Cordis gateway. Returns (reply, prompt_tokens)."""
    key = os.environ.get("CORDIS_GATEWAY_API_KEY")
    url = os.environ.get("CORDIS_GATEWAY_BASE_URL")
    if not key or not url:
        raise SystemExit("Set CORDIS_GATEWAY_API_KEY and CORDIS_GATEWAY_BASE_URL first.")

    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": 200}
    if tools:
        body["tools"] = tools
    request = urllib.request.Request(url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.load(response)
    return data["choices"][0]["message"], data.get("usage", {}).get("prompt_tokens", 0)


def run_task(task, all_tools=False):
    """Run one task. Returns the tool the model called, its searches, and tokens used.
    all_tools=True is the baseline: every tool is listed in the prompt, no search."""
    if all_tools:
        tool_list = "\n".join(f"{t['name']}: {t['description']}" for t in load("tools.json"))
        system = "Use call_tool with the right tool from this list:\n" + tool_list
        tools = [CALL_TOOL]
    else:
        system = "Find the right tool with search_tools, then use it with call_tool."
        tools = [SEARCH_TOOL, CALL_TOOL]

    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    searches = []
    tokens = 0

    for step in range(3):
        reply, used = call_model(messages, tools)
        tokens += used
        if not reply.get("tool_calls"):
            break
        messages.append({"role": "assistant", "content": reply.get("content"), "tool_calls": reply["tool_calls"]})

        for call in reply["tool_calls"]:
            args = json.loads(call["function"]["arguments"] or "{}")
            if call["function"]["name"] == "call_tool":
                return {"called": args.get("name"), "searches": searches, "tokens": tokens}

            results = search(args.get("query", ""))
            searches.append({"query": args.get("query", ""), "results": [t["name"] for t in results]})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(results)})

    return {"called": None, "searches": searches, "tokens": tokens}
