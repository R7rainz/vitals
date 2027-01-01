"""A made-up model for compare.py that speaks Anthropic's Messages API. It gives every program the same answers at the same speed, so
what is left of the time is the program's own. It never leaves this computer, and it costs nothing."""
import http.server, json, re, threading, time

SHELLS = ("run_command", "bash", "Bash")  # what each program calls its tool for commands
WORDS, PAUSE = 60, 0.02  # an answer has that many words, one every 20 ms


def letters(number):
    """The first and the last sign of that answer. They stand in no other text, so where they show, the answer shows."""
    return chr(0x5000 + 2 * number), chr(0x5001 + 2 * number)


def text_of(message):
    c = message["content"]
    return c if isinstance(c, str) else "".join(b.get("text", "") for b in c if b["type"] == "text")


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args): pass

    def do_POST(self):
        came = time.perf_counter()
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        names = {t.get("name") for t in body.get("tools") or []}
        shell = next((s for s in SHELLS if s in names), None)
        # The person's last request: `ask <number> <steps>.` Programs put notes of their own around it.
        asks = [m for one in body["messages"] if one["role"] == "user" for m in re.finditer(r"ask (\d+) (\d+)\.", text_of(one))]
        if not asks or not shell or not self.path.split("?")[0].endswith("/messages"):  # a title, a memory, a count: not the agent itself
            self.server.model.others += 1
            return self.answer(body, ["ok"])
        number, steps = int(asks[-1][1]), int(asks[-1][2])
        done = sum(b["type"] == "tool_result" for one in body["messages"] if isinstance(one["content"], list) for b in one["content"]
                   if f"step-{number}-" in json.dumps(b))
        self.server.model.seen.append({"ask": number, "done": done, "came": came, "bytes": int(self.headers["content-length"])})
        if done < steps:
            return self.answer(body, [], (shell, {"command": f"echo step-{number}-{done}", "description": "One step", "intent": "One step"}))
        first, last = letters(number)
        self.answer(body, [first] + [f"word{i}" for i in range(WORDS)] + [last], number=number)

    def answer(self, body, words, call=None, number=None):
        events = [{"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "content": [], "model": body.get("model", "x"), "usage": {"input_tokens": 5, "output_tokens": 1}}}]
        if call:
            events += [{"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "id": f"toolu_{time.time_ns()}", "name": call[0], "input": {}}},
                       {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": json.dumps(call[1])}}]
        else:
            events += [{"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}]
            events += [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": w + " "}} for w in words]
        events += [{"type": "content_block_stop", "index": 0},
                   {"type": "message_delta", "delta": {"stop_reason": "tool_use" if call else "end_turn"}, "usage": {"output_tokens": 7}}, {"type": "message_stop"}]
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("connection", "close")
        self.end_headers()
        for i, e in enumerate(events):
            if number is not None and i == len(events) - 4:  # the last word
                self.server.model.ended[number] = time.perf_counter()
            try:
                self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())
                self.wfile.flush()
            except OSError:  # the program hung up
                return
            if len(words) > 1 and e["type"] == "content_block_delta":
                time.sleep(PAUSE)

    def do_GET(self):  # the list of models
        raw = b'{"data":[],"has_more":false}'
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class Model:
    """Listens on a free port. `seen` has one entry for each request of an agent, `others` counts the rest, `ended` tells when the
    last word of an answer was sent."""
    def __init__(self):
        self.seen, self.others, self.ended = [], 0, {}
        # Fifty at once would not fit into the usual line of 5.
        class Server(http.server.ThreadingHTTPServer): request_queue_size = 128
        self.server = Server(("127.0.0.1", 0), Handler)
        self.server.daemon_threads, self.server.model = True, self
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def end(self):
        self.server.shutdown()
        self.server.server_close()
