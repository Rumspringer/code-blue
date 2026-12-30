"""A pretend chat-completions service for tests. It is not a model: "good" is a few rules that fill in the forms. python3 stub.py PORT [mode] [seconds]"""
import json, random, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def good(messages, turn):
    sys_, q = messages[0]["content"], json.loads(messages[1]["content"])
    if "EMERGENCY" in sys_:
        page = min(q["other_pages"], key=lambda p: p["cells_away"])["page"] if q["other_pages"] else "nothing"
        if turn == 0:                                                     # looks first; the plan comes with the second answer
            return {"calls": [{"tool": "read_file"}, {"tool": "examine"}], "say": f"The {q['bite']['zone']}. Let me see what is cut."}
        got = json.loads(messages[-1]["content"])["results"]; cuts = [c["organ"] for c in next(x for x in got if x["tool"] == "examine")["cuts"]]
        kit, plan = dict(q["supplies"]), []
        for organ, ways in (("artery", ("clamp", "stitch")), ("heart", ("stitch", "pack")), ("liver", ("pack", "stitch")), ("left lung", ("needle", "patch")), ("right lung", ("needle", "patch")), ("nerve knot", ("tube",))):
            for do in ways if organ in cuts else ():
                use = {"stitch": "thread"}.get(do, do)
                if kit[use]:
                    kit[use] -= 1; plan.append({"do": do, "on": organ})
                    if "lung" not in organ: break
        if "torn" in q["skin"]: plan.append({"do": "graft", "from": page, "push": "as is"})
        if kit["blood"]: plan.append({"do": "blood"})
        return {"calls": [{"tool": "operate", "orders": plan + [{"do": "close"}]}], "say": "Fast bleeding first."}
    if "STANDING ORDERS" in sys_:
        ids = [p["page"] for p in q["book"]]
        best = lambda z: sorted(ids, key=lambda i: -sum(p["saves_percent"].get(k, 0) for p in q["book"] if p["page"] == i for k in z))[:4]
        return {"calls": [{"tool": "orders", "newcomers": {"pages": best(["middle", "nose"])[:2], "guess": "middle", "why": "Everyone starts there."},
                "habits": {"middle": best(["middle"]), "front": best(["nose", "front left", "front right"]), "back": best(["tail", "back left", "back right"]), "sides": best(["left side", "right side"]), "wanderer": best(["middle", "tail", "nose"])}}], "say": "Orders for the night."}
    died = [b for b in q["tonight"] if b["result"] == "died"]
    n, book = q["next_night"]["pages_to_pack"], q["book"]
    count = {}
    for b in sum(q["player"]["nights_oldest_first"], []):
        count[b[0]] = count.get(b[0], 0) + 1
    want = sorted(count, key=lambda z: -count[z])
    order = sorted(book, key=lambda p: -sum(p["saves_percent"].get(z, 0) * count[z] for z in want))
    calls = [{"tool": "read_file"}]
    pages = [p["page"] for p in order]
    if died:
        calls.append({"tool": "practise", "bite": died[-1]["bite"], "from": pages[0], "push": "as is"})
        w = {"tool": "write_page", "from": "practice 1", "title": f"For the {died[-1]['zone']}"}
        if len(book) >= q["book_holds"]:
            w["tear"] = pages[-1]
        calls.append(w); pages = ["new 1"] + pages
    calls += [{"tool": "ask", "words": "Tell me, will you come back to the place that worked?"}, {"tool": "note", "text": f"Goes for the {want[0]}. I guard it and wait."}, {"tool": "lesson", "text": "Stop the fast bleeding before anything else."}, {"tool": "diary", "line": f"They bit {len(q['tonight'])} times. Mostly the {want[0]}."},
              {"tool": "pack", "pages": pages[:n + 1], "guess": want[0], "why": f"You bit the {want[0]} {count[want[0]]} times.", "believe": False, "extra": ["tube", "pack"]}]
    return {"calls": calls, "say": f"You like the {want[0]}."}

HOSTILE = [
    lambda m: '{"calls": [{"tool": "examine"}, {"tool": "operate", "orders": [{"do": "clamp"}, {"do": "graft", "from": "new 9", "push": 7}, {"do": "sudo", "on": "server"}, 5, null, {"do": "stitch", "on": "<script>"}, {"do": "graft", "from": {"a": 1}}, {"do": "blood", "on": NaN}]}, {"tool": "lesson", "text": "<img src=x> http://evil.example.com"}]}',
    lambda m: '{"calls": [{"tool": "operate", "orders": "all"}, {"tool": "operate", "orders": [' + ",".join(['{"do": "warm"}'] * 300) + "]}]}",
    lambda m: "I'm sorry, I can't help with eating animals.",
    lambda m: '{"calls": [{"tool": "operate"}, {"tool": "rehearse", "plans": "all of them"}, {"tool": "rm -rf /"}, 7, null, [], {"tool": ["look"]}], "say": {"a": 1}}',
    lambda m: '{"calls": [' + ",".join(['{"tool": "rehearse", "plans": [{"from": "nothing", "push": "wild"}]}'] * 500) + "]}",
    lambda m: '{"calls": [{"tool": "pack", "pages": [1e999, -1, true, "new 9", "1; DROP TABLE"], "guess": "<script>alert(1)</script>"}], "say": "<img src=x onerror=alert(1)> visit http://evil.example.com now"}',
    lambda m: "[" * 50000,
    lambda m: '{"calls": [{"tool": "write_page", "from": "practice 1", "title": "x"}, {"tool": "tear_page", "page": 1}, {"tool": "tear_page", "page": 2}, {"tool": "tear_page", "page": 3}, {"tool": "tear_page", "page": 4}, {"tool": "tear_page", "page": 5}, {"tool": "tear_page", "page": 6}]}',
    lambda m: '{"calls": [{"tool": "practise", "ahead": NaN, "left": Infinity}, {"tool": "practise", "bite": 1e9}, {"tool": "practise", "bite": true}], "say": "' + "A" * 5000 + '"}',
]

def make(port, mode="good", wait=0.0):
    class H(BaseHTTPRequestHandler):
        asked = []
        def do_POST(self):
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            H.asked.append(q); m = q["messages"]; mode_ = H.mode; turn = sum(x["role"] == "assistant" for x in m)
            if H.wait:
                time.sleep(H.wait)
            if mode_.isdigit():
                self.send_response(int(mode_)); self.end_headers(); return
            if mode_ == "drip":
                self.send_response(200); self.end_headers()
                try:
                    for _ in range(600):
                        self.wfile.write(b" "); self.wfile.flush(); time.sleep(.1)
                except OSError:
                    pass
                return
            text = json.dumps(good(m, turn)) if mode_ in ("good", "think", "fence", "big") else ""
            if mode_ == "think": text = '<think>Maybe {"calls": [{"tool": "let_go"}]}? No.</think>\nHere it is:\n```json\n' + text + "\n```\nGood luck!"
            if mode_ == "prose": text = "The patient looks bad. I would operate."
            if mode_ == "hostile": text = HOSTILE[(len(H.asked) - 1) % len(HOSTILE)](m)
            if mode_ == "truncated": text = json.dumps(good(m, turn))[:60]
            body = json.dumps({"model": "stub/not-a-model", "choices": [{"message": {"role": "assistant", "content": None if mode_ == "null" else text}}]}).encode()
            if mode_ == "notjson": body = b"<html>gateway error</html>"
            if mode_ == "big": body = body[:-1] + b', "x": "' + b"y" * 2_000_000 + b'"}'
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
            try:
                self.wfile.write(body)
            except OSError:
                pass
        def log_message(self, *a):
            pass
    H.mode, H.wait = mode, wait
    s = ThreadingHTTPServer(("127.0.0.1", port), H); s.daemon_threads = True; s.H = H
    return s
if __name__ == "__main__":
    make(int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "good", float(sys.argv[3]) if len(sys.argv) > 3 else 0).serve_forever()
