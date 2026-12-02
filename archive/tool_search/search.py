"""Search the fake tools by matching words."""
import json, os, re

FOLDER = os.path.dirname(os.path.abspath(__file__))
SKIP = {"a", "an", "the", "to", "of", "in", "on", "for", "and", "or", "my", "me", "i", "it", "is", "at"}


def load(name, default=None):
    path = os.path.join(FOLDER, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, data):
    with open(os.path.join(FOLDER, name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - SKIP


def search(query, top=5):
    """Return the tools that share the most words with the query."""
    tools = load("tools.json")
    keywords = load("keywords.json", {})  # extra words learned by cordis.py
    query_words = words(query)

    scored = []
    for tool in tools:
        text = tool["name"].replace("_", " ") + " " + tool["description"] + " " + " ".join(keywords.get(tool["name"], []))
        score = len(query_words & words(text))
        if score > 0:
            scored.append((score, tool))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [tool for _, tool in scored[:top]]
