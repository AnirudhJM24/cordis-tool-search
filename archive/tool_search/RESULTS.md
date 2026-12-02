# Results

Run on 2026-12-01 with `dominant-inference/deepseek-v4.1-flash`, temperature 0.

## Setup

- 566 fake tools: 62 hand-written (`base_tools.json`) plus 504 look-alikes from `make_tools.py`
  (e.g. `send_text_message_reminder` next to `send_sms`).
- 10 tasks: 5 train, 5 test. Each train/test pair needs the same tool, worded differently.
- Baseline: all 566 tools listed in the system prompt; the model calls one with `call_tool`.
- Search: the model sees only `search_tools(query)` and `call_tool(name)`. Search returns the top 5 tools by shared words.
- Tokens: prompt tokens per task, summed over all model calls in that task.

## Results (test tasks)

| | Right tool | Avg prompt tokens per task |
|---|---|---|
| All tools in prompt | 2/5 | 6,567 |
| Search | 3/5 | 1,006 |

The right tool was in the search results for 5/5 test and 5/5 train tasks.

## Per task

| Test task | Baseline | Search |
|---|---|---|
| Message Dave's phone | `find_contact` | `find_contact` |
| Send this email on Monday | no call, asked for recipient and body | no call, asked for recipient and body |
| Do I need an umbrella? | no call, asked for location | `get_weather` |
| When does my order arrive? | `track_package` | `track_package` |
| It's cold in here | `set_thermostat` | `set_thermostat` |

## Evolving

`python cordis.py propose` ran the train tasks. Search found the right tool for all 5, so no proposal was made.

Model search queries:

| User said | Model searched for |
|---|---|
| Do I need an umbrella? | `weather forecast` |
| Send this email on Monday | `send email` |
| Message Dave's phone | `send message to phone` |

With the task text itself as the query (no model), search finds the right tool for 2 of 5 train tasks.

## Reproduce

```
python make_tools.py
python cordis.py evaluate all     # baseline
python cordis.py evaluate         # search, test tasks
python cordis.py evaluate train   # search, train tasks
python cordis.py propose
```
