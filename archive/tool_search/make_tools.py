"""Make tools.json: the 62 hand-written tools + 504 look-alike tools.

  python make_tools.py
"""
from search import load, save

VERBS = ["send", "create", "update", "delete", "list", "get",
         "schedule", "cancel", "export", "share", "archive", "search"]

THINGS = ["text message reminder", "phone call", "voicemail", "group chat", "chat channel",
          "team announcement", "email template", "email signature", "email newsletter", "inbox rule",
          "client note", "currency rate", "exchange alert", "weather alert", "weather report",
          "forecast map", "package label", "parcel locker", "order receipt", "delivery window",
          "room temperature log", "heating schedule", "smart plug", "calendar note", "meeting room",
          "appointment slot", "schedule template", "ride receipt", "cab fare", "train ticket",
          "savings goal", "bank statement", "money request", "pdf form", "scanned image",
          "text document", "song lyrics", "music playlist", "bug report", "repo branch",
          "support ticket", "code review"]

tools = load("base_tools.json")
names = {tool["name"] for tool in tools}

for verb in VERBS:
    for thing in THINGS:
        name = verb + "_" + thing.replace(" ", "_")
        if name not in names:
            tools.append({"name": name, "description": f"{verb.capitalize()} a {thing}."})
            names.add(name)

save("tools.json", tools)
print(f"Wrote tools.json with {len(tools)} tools")
