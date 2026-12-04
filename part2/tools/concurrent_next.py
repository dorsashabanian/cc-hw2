"""Fill queue sequentially, then call /next concurrently. Use an EMPTY queue."""
import argparse, json, threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def post(base, route, payload=None):
    data = b"" if payload is None else json.dumps(payload).encode()
    req = Request(base + route, data=data, method="POST",
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=60) as r:
            return r.status, r.read().decode()
    except HTTPError as e:
        return e.code, e.read().decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--count", type=int, default=200)
    a = ap.parse_args()
    base = a.url.rstrip("/")
    names = [f"student-{i:03d}" for i in range(a.count)]
    for n in names:
        assert post(base, "/join", {"name": n})[0] == 200
    start = threading.Event()

    def nxt():
        start.wait()
        return post(base, "/next")

    with ThreadPoolExecutor(max_workers=a.count) as pool:
        futs = [pool.submit(nxt) for _ in range(a.count)]
        start.set()
        results = [f.result() for f in futs]
    taken = [b for s, b in results if s == 200]
    wanted = Counter(names)
    got = Counter(taken)
    final = post(base, "/next")
    ok = got == wanted and final == (404, "empty")
    print(json.dumps({"taken": len(taken),
                      "duplicates": [n for n, c in got.items() if c > 1],
                      "missing": list((wanted - got).elements()),
                      "final_next": final, "passed": ok}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
