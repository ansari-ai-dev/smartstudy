"""API sweep: probes every endpoint of the backend for crashes (HTTP 5xx) and missing protection.

It reads /openapi.json, so it also covers endpoints that are added later.
Probes per endpoint:
  1. no token            -> must be 401 (except register, login and health)
  2. unknown id          -> GET and DELETE must answer 404
  3. id that is text     -> GET and DELETE must answer 422
  4. empty JSON body {}  -> POST, PUT and PATCH must not crash (no 5xx) and must not answer 401
Any 5xx answer is a bug. Run (no Python needed on Windows):
    docker compose exec -T backend python - < scripts\\api_sweep.py

The sweep uses a throw-away user (sweep-<time>@example.com). All data is synthetic.
"""
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request

BACKEND = os.environ.get("BACKEND_URL", "http://localhost:8000")
PASSWORD = "Test12345"
PUBLIC = {"/api/health", "/api/auth/register", "/api/auth/login"}
METHODS = ("get", "post", "put", "patch", "delete")
results = {"PASS": 0, "FAIL": 0}


def request(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BACKEND + path, data=data, method=method.upper())
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw, status = resp.read(), resp.status
    except urllib.error.HTTPError as err:
        raw, status = err.read(), err.code
    except Exception:
        return 0, None  # no connection
    try:
        return status, json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        return status, None


def probe(label, status, ok):
    word = "PASS" if ok else "FAIL"
    results[word] += 1
    print("%-5s %-58s -> %s" % (word, label, status if status else "no connection"))


def main():
    print("SmartStudy API sweep (all data is synthetic)")
    print("backend=%s" % BACKEND)
    status, spec = request("get", "/openapi.json")
    if status != 200 or not isinstance(spec, dict):
        print("Cannot read /openapi.json (status %s). Is the backend running?" % status)
        sys.exit(1)
    paths = spec.get("paths", {})

    email = "sweep-%d%04d@example.com" % (int(time.time()), random.randint(0, 9999))
    request("post", "/api/auth/register", {"name": "Sweep (synthetic)", "email": email, "password": PASSWORD})
    status, data = request("post", "/api/auth/login", {"email": email, "password": PASSWORD})
    token = data.get("access_token") if status == 200 and isinstance(data, dict) else None
    if not token:
        print("Cannot log in the sweep user (status %s). Stopping." % status)
        sys.exit(1)

    count = 0
    for path in sorted(paths):
        for method in METHODS:
            if method not in paths[path]:
                continue
            count += 1
            name = "%s %s" % (method.upper(), path)
            real = re.sub(r"\{[^}]+\}", "999999", path)
            text = re.sub(r"\{[^}]+\}", "abc", path)

            if path not in PUBLIC:
                status, _ = request(method, real, {} if method in ("post", "put", "patch") else None)
                probe(name + " without token", status, status == 401)
            if "{" in path and method in ("get", "delete"):
                status, _ = request(method, real, token=token)
                probe(name + " unknown id", status, status == 404)
                status, _ = request(method, text, token=token)
                probe(name + " id is text", status, status == 422)
            if method in ("post", "put", "patch"):
                status, _ = request(method, real, {}, token)
                probe(name + " empty body", status, status != 0 and status != 401 and status < 500)

    print("")
    print("Endpoints probed: %d. Result: %d PASS, %d FAIL" % (count, results["PASS"], results["FAIL"]))
    if results["FAIL"]:
        print("Every FAIL is a candidate bug. Check it against docs/api-contract.md, then log it with an owner.")
    sys.exit(1 if results["FAIL"] else 0)


main()