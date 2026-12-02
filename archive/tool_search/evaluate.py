"""Run the agent on the train or test tasks and count how often it gets them right."""
from agent import run_task
from search import load


def evaluate(split="test", all_tools=False):
    tasks = load("tasks.json")[split]
    found = 0    # search showed the right tool
    correct = 0  # model called the right tool
    tokens = 0
    misses = []  # tasks where search never showed the right tool

    for task in tasks:
        result = run_task(task["task"], all_tools)
        was_found = any(task["tool"] in s["results"] for s in result["searches"])
        was_correct = result["called"] == task["tool"]

        found += was_found
        correct += was_correct
        tokens += result["tokens"]
        if not was_found:
            misses.append({"tool": task["tool"], "queries": [s["query"] for s in result["searches"]]})
        print(f"{'OK  ' if was_correct else 'FAIL'} wanted {task['tool']}, got {result['called']}")

    search_line = "" if all_tools else f"search found it: {found}/{len(tasks)}   "
    print(f"\nright tool: {correct}/{len(tasks)}   {search_line}avg tokens: {tokens // len(tasks)}")
    return {"found": found, "correct": correct, "misses": misses}
