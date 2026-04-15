#!/usr/bin/env python3
"""
MORO Smoke Test
Verifies the backend stack end-to-end without needing the frontend.
Run from the backend/ directory:

    python smoke_test.py

Requires the server to be running on localhost:8000.
"""

import sys
import json
import time
import urllib.request
import urllib.error


BASE = "http://localhost:8000"

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"


def request(method: str, path: str, body=None):
    url = BASE + path
    data = json.dumps(body).encode() if body else None
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except Exception as e:
        return 0, {"error": str(e)}


def check(label: str, status: int, body: dict, assertions=None):
    ok = 200 <= status < 300
    if ok and assertions:
        try:
            assertions(body)
        except AssertionError as e:
            ok = False
            print(f"  {RED}✗ {label}{RESET} — assertion failed: {e}")
            return False

    sym = f"{GREEN}✓{RESET}" if ok else f"{RED}✗{RESET}"
    print(f"  {sym} {label} ({status})")
    if not ok:
        print(f"    {RED}{json.dumps(body, indent=2)[:300]}{RESET}")
    return ok


def run_tests():
    print(f"\n{BOLD}{CYAN}══ MORO Backend Smoke Test ══{RESET}\n")
    passed = failed = 0

    # ── Health ─────────────────────────────────────────────────────────
    print(f"{BOLD}1. Health Check{RESET}")
    s, b = request("GET", "/health")
    if check("Server responds", s, b):
        passed += 1
        print(f"     graph_loaded={b.get('graph_loaded')} | nodes={b.get('nodes')} | edges={b.get('edges')}")
    else:
        failed += 1

    # ── Graph Stats ────────────────────────────────────────────────────
    print(f"\n{BOLD}2. Graph Stats{RESET}")
    s, b = request("GET", "/api/graph/stats")
    if check("Graph stats endpoint", s, b,
             lambda b: assert_(b.get("nodes", 0) > 0, "graph has no nodes")):
        passed += 1
    else:
        failed += 1

    # ── Preferences ────────────────────────────────────────────────────
    print(f"\n{BOLD}3. Preferences{RESET}")
    s, b = request("GET", "/api/preferences")
    if check("Preferences list", s, b,
             lambda b: assert_(len(b.get("preferences", [])) >= 5, "expected ≥5 preferences")):
        passed += 1
    else:
        failed += 1

    # ── Route Generation ───────────────────────────────────────────────
    test_cases = [
        ("Ernakulam → Vytilla (balanced)",  [9.9816, 76.2999], [9.9414, 76.3175], "balanced"),
        ("Aluva → Fort Kochi (eco)",        [10.1004, 76.3571], [9.9657, 76.2424], "eco"),
        ("MG Road → Kakkanad (fast)",       [9.9757, 76.2908], [10.0103, 76.3497], "fast"),
        ("Edapally → Vytilla (cheap)",      [10.0214, 76.3073], [9.9414, 76.3175], "cheap"),
        ("Ernakulam → Kalamassery (trans)", [9.9816, 76.2999], [10.0539, 76.3225], "transfers"),
    ]

    print(f"\n{BOLD}4. Route Generation (5 scenarios){RESET}")
    for label, src, dst, pref in test_cases:
        t0 = time.time()
        s, b = request("POST", "/api/routes", {
            "source": src, "destination": dst, "preference": pref, "max_routes": 5
        })
        elapsed = (time.time() - t0) * 1000

        def validate_routes(body):
            routes = body.get("routes", [])
            assert len(routes) >= 1, f"expected ≥1 route, got {len(routes)}"
            for r in routes:
                assert "geometry" in r, "route missing geometry"
                assert len(r["geometry"]) >= 2, "geometry has < 2 points"
                assert "metrics" in r, "route missing metrics"
                m = r["metrics"]
                assert m["time_minutes"] > 0, "invalid travel time"
                assert m["distance_km"] > 0, "invalid distance"
                assert m["emissions_kg"] >= 0, "invalid emissions"

        ok = check(f"{label} [{elapsed:.0f}ms]", s, b, validate_routes)
        if ok:
            passed += 1
            routes = b.get("routes", [])
            print(f"     → {len(routes)} routes | time range: "
                  f"{min(r['metrics']['time_minutes'] for r in routes):.0f}–"
                  f"{max(r['metrics']['time_minutes'] for r in routes):.0f} min")
        else:
            failed += 1

    # ── Feedback Endpoint ──────────────────────────────────────────────
    print(f"\n{BOLD}5. GNN Feedback{RESET}")
    s, b = request("POST", "/api/feedback", {"route_id": 1, "rating": 5, "preference": "balanced"})
    if check("Feedback submission", s, b):
        passed += 1
    else:
        failed += 1

    # ── Error Cases ────────────────────────────────────────────────────
    print(f"\n{BOLD}6. Error Handling{RESET}")
    s, b = request("POST", "/api/routes", {
        "source": [9.9816, 76.2999],
        "destination": [9.9816, 76.2999],  # same as source
        "preference": "balanced"
    })
    if check("Same source+dest → 400", s, b,
             lambda b: assert_(s == 400, f"expected 400, got {s}")):
        passed += 1
    else:
        failed += 1

    # ── Summary ────────────────────────────────────────────────────────
    total = passed + failed
    print(f"\n{BOLD}{'═' * 40}{RESET}")
    if failed == 0:
        print(f"{GREEN}{BOLD}  ALL {total} TESTS PASSED ✓{RESET}")
    else:
        print(f"{RED}{BOLD}  {failed}/{total} TESTS FAILED{RESET}")
        print(f"{GREEN}  {passed}/{total} passed{RESET}")
    print()

    return failed == 0


def assert_(condition, message):
    if not condition:
        raise AssertionError(message)


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
