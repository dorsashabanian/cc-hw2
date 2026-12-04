# Lab queue

## Tests (no Docker)
```bash
cd part2
python -m pip install -r requirements-dev.txt
pytest
```

## Run (3 replicas behind nginx)
```bash
cd part2
cp .env.example .env            # PORT_APP=8000
docker compose up -d --build --scale app=3
docker compose restart proxy    # nginx reads app addresses at start
docker compose ps
curl localhost:8000/health
python tools/concurrent_join.py --url http://localhost:8000 --drain   # on an EMPTY queue
docker compose logs proxy | grep upstream=   # shows the 3 replica addresses
```
Single replica (part 5.2): `docker compose up --build` (add `ports: ["${PORT_APP}:8000"]` to `app` temporarily).

## Race condition experiment
1. Copy `experiments/queue_unsafe.py` over `app/queue.py`, commit, rebuild, run the concurrent script, record result.
2. Restore the locked `app/queue.py`, rebuild, repeat.

Lock: `flock(LOCK_EX)` on `/data/queue.lock` (separate permanent file) around read + modify + write + result.
`take` and `join` write a unique temp file in the same dir and `os.replace` it (atomic, no half-written file).
A shared volume only shares bytes; it gives no mutual exclusion between processes.

## Concurrent next experiment (empty queue first!)
```bash
python tools/concurrent_next.py --url http://localhost:8000
```
