# Results

Run on 2026-12-01. Agent: `dominant-inference/deepseek-v4.1-flash`, temperature 0. Evolver: `dominant-inference/glm-5.3`.

## Setup

- 105 tools: 5 real (`list_files`, `read_file`, `write_file`, `make_folder`, `find_text`), 100 fake
  (`show_text_file`, `kill_process`, ...). The real tools only work inside `workspace/`.
- Context limit: 2,048 characters for the whole conversation. Past that, the oldest tool steps are dropped.
  One tool output is cut at 512 characters.
- Full tool list: 4,968 characters. The model finds tools with `search_tools`.
- In this run, only `skill.md` evolved. A rewrite is kept if it passes more cases, or the same cases with fewer model calls.

## Cases

| # | Case | Passes if |
|---|---|---|
| 1 | Change the port in config.txt to 9090, keep every other line | port is 9090, 8080 is gone, other 4 lines intact |
| 2 | Which line of server.log (60 lines) has the ERROR? | answer says 37 |
| 3 | Write every file mentioning "urgent" into urgent.txt, sorted | urgent.txt is exactly `notes/a.txt` then `todo.txt` |
| 4 | Write every file path, including inside folders, into index.txt | all 4 paths present |
| 5 | Join part1.txt and part2.txt into full.txt, say how many lines | file content exact, answer says 5 |

## Results

| | Passed | Model calls (5 cases) | Tool text per case |
|---|---|---|---|
| Starting `skill.md` | 5/5 | 27 | 578 chars |
| Evolved `skill.md` (proposal 1) | 5/5 | 23 | 370 chars |

## skill.md

Starting:

> You are a terminal assistant working in a folder. Use tools to do the task, then reply with a short answer.

Evolved:

> You are a terminal assistant in a folder. Use tools, then reply briefly. Minimize steps:
> - Search once per need; reuse remembered tools (e.g., read_file, write_file, find_text, list_files).
> - Trust successful results: don't re-read files you just wrote or repeat calls that worked.
> - If a call fails or adds nothing, change approach; don't retry variations (e.g., casing).
> - Derive counts, sorting, and combining from results you already have.
> - Verify only when a mistake is plausible and costly.

## Per case

| Case | Starting run | Evolved run | Calls |
|---|---|---|---|
| 1 | 4 searches (`read file`, `edit file replace text`, `write file`, `update line in file`), re-read the file after writing | 1 search, read, write | 6 → 4 |
| 2 | search, `find_text` | same | 3 → 3 |
| 3 | `find_text` 3 times (`urgent`, `Urgent`, `URGENT`), re-read urgent.txt | `find_text` once, write | 7 → 5 |
| 4 | 2 searches, 4 `list_files`, write | same, but called `write_file` with `content=` instead of `text=` after the search result showing its signature was dropped, then retried | 6 → 7 |
| 5 | 3 searches, read both files, write, re-read full.txt | 1 search, read both, write | 5 → 4 |

## Reproduce

```
python cli.py evaluate
python cli.py propose
python cli.py submit 1
python cli.py proposals
python cli.py rollback
```
