# harness

```
terminal_agent/   the project
archive/          first harness scripts and the first tool search experiment
```

## terminal_agent

an agent that does small jobs in a folder: edit a file, find a line in a log, list files.

- 5 real tools (`list_files`, `read_file`, `write_file`, `make_folder`, `find_text`) mixed in with 100 fake ones
- the whole conversation has to fit in 2048 characters. the full tool list is ~5000
- the model gets two tools: one to search for tools, one to run a tool
- the real tools only work inside `terminal_agent/workspace/`

evolving:

1. run the 5 test cases
2. glm reads the runs and rewrites `skill.md` (instructions) and/or `agent.py` (code)
3. run the test cases again with the new version
4. keep it if it passes more cases, or the same cases with fewer model calls. otherwise discard it

### run it

set the three keys from the course quick start doc, then:

```
cd terminal_agent
python cli.py evaluate        # run the 5 test cases
python cli.py evaluate all    # same, listing every tool instead of searching
python cli.py propose         # glm suggests a new version
python cli.py submit 1        # test proposal 1, keep it if it's better
python cli.py proposals       # list proposals
python cli.py rollback        # undo the last kept change
python cli.py agent "make a folder called logs"   # run one task
```

### files

| file | what it does | glm can change it |
|---|---|---|
| `cli.py` | the commands above | no |
| `agent.py` | the agent loop | yes |
| `skill.md` | the agent's instructions | yes |
| `tools.py` | tools, search, workspace sandbox | no |
| `model.py` | model calls, enforces the 2048 limit | no |
| `tasks.json` | the 5 test cases | no |

glm's code is checked before it runs: it has to compile, define `run_task`, and not use shell commands, file deletion, or `tasks.json`.

### results

[terminal_agent/RESULTS.md](terminal_agent/RESULTS.md)

| | passed | model calls | tool text per case |
|---|---|---|---|
| starting `skill.md` | 5/5 | 27 | 578 chars |
| evolved `skill.md` | 5/5 | 23 | 370 chars |

full tool list: 4968 chars.

## archive

- `harness.py`, `harness_tool.py`: first harness scripts
- `tool_search/`: 566 fake tools, keyword search, glm adds keywords to the index. [archive/tool_search/RESULTS.md](archive/tool_search/RESULTS.md)

## cordis

- cordis evolution only changed `SKILL.md` in all 9 of my proposals, including one that asked for code changes
- the cordis harness code sends no tools to the model
- every `cordis-agent` run submits an evolution proposal
