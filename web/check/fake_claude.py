#!/usr/bin/env python3
"""Stands in for Claude Code, so the page can be tried with realistic agents for free. Set VITALS_CLAUDE to this file.
Words in square brackets steer it: [steps 40] [pace 50] (milliseconds per step) [ask] [fail] [helpers 3] [hostile]."""
import json, random, re, sys, time, urllib.request

prompt = sys.stdin.read().split("The request now:\n")[-1]
rng = random.Random(prompt)


def option(name, default=0):
    found = re.search(rf"\[{name}(?: (\d+))?\]", prompt)
    return int(found[1] or 1) if found else default


PACE = option("pace", 400) / 1000
HOSTILE = "<img src=x onerror=\"document.title='HACKED'\"><script>document.title='HACKED'</script> [x](javascript:alert(1)) \u202e"
STEPS = [
    ("Read", {"file_path": "/work/shop/src/session.ts"}, "export function readSession(cookie: string) {\n  return parse(cookie)\n}"),
    ("Grep", {"pattern": "expiresAt"}, "src/session.ts:14\nsrc/login.ts:52"),
    ("Edit", {"file_path": "/work/shop/src/session.ts", "old_string": "return parse(cookie)", "new_string": "return parse(cookie) ?? renew()"}, "The file was updated"),
    ("Bash", {"command": "npm test -- session", "description": "Run the session tests"}, "14 passed, 0 failed"),
    ("Bash", {"command": "git diff --stat", "description": "Check what changed so far"}, " src/session.ts | 6 +++---"),
    ("WebFetch", {"url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies"}, "Cookies: Max-Age takes priority over Expires"),
    ("Write", {"file_path": "/work/shop/tests/renew.test.ts", "content": "test('renews', () => {})"}, "The file was created"),
]
ANSWER = """The login now survives a restart.

## What was wrong
The session was read once and never renewed, so it ended after **15 minutes** even while someone was working.

## What changed
- `session.ts` renews a session that is about to end
- `renew.test.ts` covers three cases:
  - still valid
  - nearly over
  - already over

| Check | Result |
|---|---|
| Unit tests | 14 passed |
| Login by hand | works |

```
npm test -- session
```
One thing to decide later: how long a session may live at most. See https://example.com/sessions."""


def out(**line):
    print(json.dumps(line), flush=True)


def message(role, **block):
    out(type=role, message={"content": [block]})


def daemon(path, body):
    config = json.loads(sys.argv[sys.argv.index("--mcp-config") + 1])["mcpServers"]["vitals"]["args"]
    _, agent, home, port = config
    with open(f"{home}/key") as f:
        key = f.read().strip()
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path.format(agent=agent)}", json.dumps({k: v.format(agent=agent) if isinstance(v, str) else v for k, v in body.items()}).encode(),
                                     {"Authorization": f"Bearer {key}"})
    urllib.request.urlopen(request, timeout=10).read()


def step(i, number):
    name, given, result = STEPS[i % len(STEPS)]
    if HOSTILE and option("hostile"):
        given, result = {**given, "description": HOSTILE, "file_path": HOSTILE}, HOSTILE
    message("assistant", type="tool_use", id=f"t{number}", name=name, input=given)
    time.sleep(PACE * rng.uniform(0.5, 1.5))
    bad = rng.random() < 0.07
    message("user", type="tool_result", tool_use_id=f"t{number}", is_error=bad, content="Command failed with exit code 1" if bad else result)


out(type="system", subtype="init", session_id="fake", model="claude-sonnet-5-6")
out(type="rate_limit_event", rate_limit_info={"status": "allowed", "resetsAt": int(time.time()) + 7200, "utilization": 0.34,
                                              "unifiedWindows": {"five_hour": {"utilization": 0.34, "resetsAt": int(time.time()) + 7200}}})
if option("helpers"):
    message("assistant", type="text", text="This splits into independent parts, so I am giving them to helpers.")
    for i, (name, task) in enumerate([("Test writer", "Write tests for the renewal"), ("Doc reader", "Find how cookies expire"), ("Reviewer", "Review the change with fresh eyes"), ("Log checker", "Look for failed logins in the logs")][: option("helpers")]):
        message("assistant", type="tool_use", id=f"h{i}", name="mcp__vitals__start_helper", input={"name": name, "task": task})
        daemon("/api/agents", {"name": name, "dir": "/tmp", "prompt": f"{task} [pace {int(PACE * 1000)}] [steps {5 + i * 6}]", "parent": "{agent}"})
        message("user", type="tool_result", tool_use_id=f"h{i}", content="Started")
else:
    message("assistant", type="thinking", thinking="The report says people are logged out while working. I should first see how a session is read, then how long it lives.")
    for i in range(option("steps", 8)):
        step(rng.randrange(len(STEPS)), i)
if option("ask"):
    daemon("/api/agents/{agent}/need", {"text": "How long may a login last at most?\n1. One day\n2. Thirty days, which is what most shops do"})
if option("fail"):
    out(type="result", is_error=True, result="The project does not build: src/cart.ts line 20 has a type error", usage={"input_tokens": 900, "output_tokens": 80})
    sys.exit()
answer = HOSTILE if option("hostile") else "I asked you a question before I go on." if option("ask") else ANSWER
for piece in re.findall(r"\S+\s*", answer):
    out(type="stream_event", event={"delta": {"type": "text_delta", "text": piece}})
    time.sleep(min(PACE, 0.05))
message("assistant", type="text", text=answer)
out(type="result", is_error=False, result=answer, total_cost_usd=round(rng.uniform(0.02, 0.9), 4),
    usage={"input_tokens": rng.randrange(2000, 30000), "cache_read_input_tokens": rng.randrange(50000, 900000), "output_tokens": rng.randrange(500, 9000)})
