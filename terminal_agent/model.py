"""Talks to the models. GLM can't change this file."""
import json, os, time, urllib.error, urllib.request
from tools import CONTEXT

MODEL = os.environ.get("CORDIS_BASE_MODEL", "dominant-inference/deepseek-v4.1-flash")


def size(messages):
    """How many characters a conversation takes up."""
    return sum(len(m.get("content") or "") + len(json.dumps(m.get("tool_calls", ""))) for m in messages)


def call_model(messages, tools=None, model=MODEL, max_tokens=300, timeout=90):
    """Send messages to the Cordis gateway and return the reply.
    Agent requests (the ones with tools) must fit in CONTEXT characters."""
    if tools and size(messages) > CONTEXT:
        raise ValueError(f"conversation is {size(messages)} characters, over the {CONTEXT} limit")

    key = os.environ.get("CORDIS_GATEWAY_API_KEY")
    url = os.environ.get("CORDIS_GATEWAY_BASE_URL")
    if not key or not url:
        raise SystemExit("Set CORDIS_GATEWAY_API_KEY and CORDIS_GATEWAY_BASE_URL first.")
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": max_tokens}
    if tools:
        body["tools"] = tools
    request = urllib.request.Request(url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(3):  # retry on 5xx errors
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)["choices"][0]["message"]
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == 2:
                raise
            print(f"(model server error {error.code}, retrying in 10s)")
            time.sleep(10)
