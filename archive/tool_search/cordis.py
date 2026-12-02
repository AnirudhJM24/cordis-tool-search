"""Commands:
  python cordis.py search text message       try the search (no API calls)
  python cordis.py agent "Text Sarah I'm late"
  python cordis.py evaluate                  score on test tasks
  python cordis.py evaluate train            score on train tasks
  python cordis.py evaluate all              baseline: every tool in the prompt, no search
  python cordis.py propose                   GLM suggests keywords for tools search missed
  python cordis.py proposals                 list proposals
  python cordis.py submit 1                  try proposal 1, keep it only if search gets better
  python cordis.py status                    how many versions are installed
  python cordis.py rollback                  undo the last installed proposal
"""
import json, re, sys
from agent import run_task, call_model
from evaluate import evaluate
from search import search, load, save

GLM = "dominant-inference/glm-5.3"


def ask_glm_for_keywords(tool, queries):
    prompt = (f"A search for tools missed this tool: {tool['name']}: {tool['description']}\n"
              f"The searches were: {queries}\n"
              "Give 5 short general keywords people use when they need this tool. "
              "Reply with only a JSON list of strings.")
    reply, tokens = call_model([{"role": "user", "content": prompt}], model=GLM)
    found = re.search(r"\[.*?\]", reply.get("content") or "", re.S)
    return json.loads(found.group()) if found else []


def propose():
    result = evaluate("train")
    if not result["misses"]:
        print("Search already finds every tool. Nothing to propose.")
        return

    tools = {tool["name"]: tool for tool in load("tools.json")}
    changes = {}
    for miss in result["misses"]:
        changes[miss["tool"]] = ask_glm_for_keywords(tools[miss["tool"]], miss["queries"])
        print(f"  {miss['tool']}: +{changes[miss['tool']]}")

    proposals = load("proposals.json", [])
    number = len(proposals) + 1
    proposals.append({"id": number, "status": "proposed", "found_before": result["found"], "changes": changes})
    save("proposals.json", proposals)
    print(f"\nSaved proposal {number}. Try it with:  python cordis.py submit {number}")


def show_proposals():
    for p in load("proposals.json", []):
        print(f"{p['id']}  {p['status']:9}  found before: {p['found_before']}  "
              f"after: {p.get('found_after', '-')}  tools: {', '.join(p['changes'])}")


def submit(number):
    proposals = load("proposals.json", [])
    proposal = proposals[int(number) - 1]
    if proposal["status"] != "proposed":
        print(f"Proposal {number} is already {proposal['status']}.")
        return

    # Add the proposed keywords and test
    old = load("keywords.json", {})
    new = dict(old)
    for tool, words in proposal["changes"].items():
        new[tool] = old.get(tool, []) + words
    save("keywords.json", new)
    result = evaluate("train")
    proposal["found_after"] = result["found"]

    if result["found"] > proposal["found_before"]:
        history = load("history.json", [])
        history.append(old)  # remember the old keywords so we can roll back
        save("history.json", history)
        proposal["status"] = "installed"
        print(f"INSTALLED: search found {proposal['found_before']} -> {result['found']}")
    else:
        save("keywords.json", old)
        proposal["status"] = "rejected"
        print(f"REJECTED: search found {proposal['found_before']} -> {result['found']}, no better")

    save("proposals.json", proposals)


def status():
    print(f"Version: {len(load('history.json', []))}")
    print(f"Tools with learned keywords: {len(load('keywords.json', {}))}")
    print(f"Proposals: {len(load('proposals.json', []))}")


def rollback():
    history = load("history.json", [])
    if not history:
        print("Nothing to roll back.")
        return
    save("keywords.json", history.pop())
    save("history.json", history)
    print(f"Rolled back to version {len(history)}")


command = sys.argv[1] if len(sys.argv) > 1 else ""
args = sys.argv[2:]

if command == "search":
    for tool in search(" ".join(args)):
        print(f"{tool['name']:22} {tool['description']}")
elif command == "agent":
    print(run_task(" ".join(args)))
elif command == "evaluate":
    evaluate("train" if "train" in args else "test", all_tools="all" in args)
elif command == "propose":
    propose()
elif command == "proposals":
    show_proposals()
elif command == "submit":
    submit(args[0])
elif command == "status":
    status()
elif command == "rollback":
    rollback()
else:
    print(__doc__)
