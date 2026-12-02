"""
python cli.py agent "make a folder called logs"   run one task
python cli.py evaluate        run the 5 test cases
python cli.py evaluate all    same, but list every tool instead of searching
python cli.py propose         GLM suggests a new skill.md and agent.py
python cli.py proposals       list proposals
python cli.py submit 1        test proposal 1, keep it if it's better
python cli.py rollback        undo the last kept proposal
"""
import difflib, json, os, shutil, subprocess, sys
from model import call_model
from tools import FOLDER, WORKSPACE, CONTEXT, all_tools_text

GLM = "dominant-inference/glm-5.3"

# GLM's agent.py can't contain these.
BANNED = ["subprocess", "os.system", "shutil", "rmtree", "os.remove", "unlink",
          "eval(", "exec(", "__import__", "socket", "tasks.json"]


def path(name):
    return os.path.join(FOLDER, name)


def read(name):
    with open(path(name), encoding="utf-8") as f:
        return f.read()


def write(name, text):
    with open(path(name), "w", encoding="utf-8") as f:
        f.write(text)


def load(name, default=None):
    return json.loads(read(name)) if os.path.exists(path(name)) else default


def save(name, data):
    write(name, json.dumps(data, indent=2))


# ---------- running the test cases ----------

def setup(files):
    """Empty workspace/ and put a case's starting files in it."""
    shutil.rmtree(WORKSPACE, ignore_errors=True)
    for name, text in files.items():
        full = os.path.join(WORKSPACE, name)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
    os.makedirs(WORKSPACE, exist_ok=True)


def passed(case, answer):
    for check in case["checks"]:
        if "answer_has" in check:
            if check["answer_has"].lower() not in answer.lower():
                return False
            continue
        full = os.path.join(WORKSPACE, check["file"])
        if not os.path.isfile(full):
            return False
        text = open(full, encoding="utf-8").read()
        if ("has" in check and check["has"] not in text) \
                or ("not" in check and check["not"] in text) \
                or ("is" in check and text.strip() != check["is"]):
            return False
    return True


def evaluate(all_tools=False):
    from agent import run_task
    passes, calls, chars, runs = 0, 0, 0, []

    for case in load("tasks.json"):
        setup(case["files"])
        try:
            result = run_task(case["task"], all_tools)
        except Exception as error:  # a broken agent just fails the case
            result = {"answer": f"crashed: {error}", "log": [], "tool_chars": 0, "calls": 12}
        ok = passed(case, result["answer"])
        passes += ok
        calls += result["calls"]
        chars += result["tool_chars"]
        print(f"{'PASS' if ok else 'FAIL'}  {case['task']}  ({result['calls']} calls)")
        for line in result["log"]:
            print("      " + line)
        runs.append({"task": case["task"], "passed": ok, "steps": result["log"], "answer": result["answer"][:200]})

    print(f"\npassed {passes}/{len(runs)}, {calls} model calls, {chars // len(runs)} chars of tool text per case "
          f"(full tool list is {len(all_tools_text())}, context limit is {CONTEXT})")
    if not all_tools:
        save("last_run.json", {"skill": read("skill.md"), "agent": read("agent.py"),
                               "passes": passes, "calls": calls, "runs": runs})


# ---------- evolving ----------

def propose():
    last = load("last_run.json")
    if not last or last["skill"] != read("skill.md") or last["agent"] != read("agent.py"):
        evaluate()
        last = load("last_run.json")

    failed = [run for run in last["runs"] if not run["passed"]]
    if failed:
        problem = "It failed these tasks:\n" + json.dumps(failed, indent=1)
    else:
        problem = "It passed every task but wasted steps. Its runs:\n" + json.dumps(last["runs"], indent=1)

    prompt = f"""You improve an AI agent that does terminal tasks with tools. You can change two files.

=== skill.md ===
{read("skill.md")}

=== agent.py ===
{read("agent.py")}

You can't change tools.py or model.py. model.py refuses any agent request over {CONTEXT} characters.

{problem}

Change skill.md, agent.py, or both, so it does tasks like these right with fewer model calls.
Keep run_task(task, all_tools=False) returning answer, log, tool_chars and calls.
Standard library only. Don't read tasks.json or hardcode answers. Don't delete files or run shell commands.
Keep skill.md under 500 characters.

Reply in exactly this format:
=== skill.md ===
<new skill.md>
=== agent.py ===
<new agent.py, or UNCHANGED>"""

    reply = call_model([{"role": "user", "content": prompt}], model=GLM, max_tokens=16000, timeout=600)
    reply = reply.get("content") or ""
    if "=== skill.md ===" not in reply or "=== agent.py ===" not in reply:
        print("GLM didn't reply in the right format. Try again.")
        return

    skill_part, agent_part = reply.split("=== agent.py ===", 1)
    skill = skill_part.split("=== skill.md ===", 1)[1].strip() + "\n"
    agent = agent_part.strip().removeprefix("```python").removeprefix("```").removesuffix("```").strip() + "\n"
    if agent.strip() == "UNCHANGED":
        agent = read("agent.py")

    try:
        compile(agent, "agent.py", "exec")
    except SyntaxError as error:
        print(f"GLM's agent.py has a syntax error: {error}. Try again.")
        return
    bad = [word for word in BANNED if word in agent]
    if bad or "def run_task(" not in agent:
        print(f"GLM's agent.py can't be used ({bad or 'no run_task'}). Try again.")
        return

    proposals = load("proposals.json", [])
    proposals.append({"id": len(proposals) + 1, "status": "proposed",
                      "before": [last["passes"], last["calls"]], "skill": skill, "agent": agent})
    save("proposals.json", proposals)

    print(f"new skill.md:\n{skill}")
    diff = difflib.unified_diff(read("agent.py").splitlines(), agent.splitlines(), "agent.py", "proposed", lineterm="")
    print("\n".join(diff) or "agent.py: no change")
    print(f"\nnext: python cli.py submit {len(proposals)}")


def show_proposals():
    for p in load("proposals.json", []):
        after = p.get("after", ["?", "?"])
        print(f"{p['id']}  {p['status']:9}  passed {p['before'][0]} -> {after[0]}, calls {p['before'][1]} -> {after[1]}")


def submit(number):
    proposals = load("proposals.json", [])
    p = proposals[int(number) - 1]
    if p["status"] != "proposed":
        print(f"proposal {number} is already {p['status']}")
        return

    old = {"skill": read("skill.md"), "agent": read("agent.py")}
    write("skill.md", p["skill"])
    write("agent.py", p["agent"])

    # test in a separate process so a broken agent.py can't crash this one
    if os.path.exists(path("last_run.json")):
        os.remove(path("last_run.json"))
    subprocess.run([sys.executable, "cli.py", "evaluate"], cwd=FOLDER)
    result = load("last_run.json", {"passes": 0, "calls": 999})
    p["after"] = [result["passes"], result["calls"]]

    # better = more passes, or same passes with fewer calls
    if (p["after"][0], -p["after"][1]) > (p["before"][0], -p["before"][1]):
        save("history.json", load("history.json", []) + [old])
        p["status"] = "kept"
    else:
        write("skill.md", old["skill"])
        write("agent.py", old["agent"])
        p["status"] = "rejected"
    save("proposals.json", proposals)
    print(f"\n{p['status'].upper()}: passed {p['before'][0]} -> {p['after'][0]}, calls {p['before'][1]} -> {p['after'][1]}")


def rollback():
    history = load("history.json", [])
    if not history:
        print("nothing to roll back")
        return
    old = history.pop()
    write("skill.md", old["skill"])
    write("agent.py", old["agent"])
    save("history.json", history)
    print("rolled back")


# ---------- commands ----------

command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])

if command == "agent":
    from agent import run_task
    os.makedirs(WORKSPACE, exist_ok=True)
    result = run_task(" ".join(args))
    print("\n".join(result["log"]) + "\n\n" + result["answer"])
elif command == "evaluate":
    evaluate(all_tools="all" in args)
elif command == "propose":
    propose()
elif command == "proposals":
    show_proposals()
elif command == "submit":
    submit(args[0])
elif command == "rollback":
    rollback()
else:
    print(__doc__)
