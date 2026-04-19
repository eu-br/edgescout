#!/usr/bin/env python3
"""
Debug script — shows exactly what API-Football returns for odds
Run: python3 debug_odds.py YOUR_API_KEY
"""
import sys, json, subprocess

try:
    import requests
    requests.packages.urllib3.disable_warnings()
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "--quiet"])
    import requests
    requests.packages.urllib3.disable_warnings()

API_KEY  = sys.argv[1] if len(sys.argv) > 1 else ""
BASE     = "https://v3.football.api-sports.io"
SESSION  = requests.Session()
SESSION.verify = False

def fetch(path):
    r = SESSION.get(BASE + path, headers={"x-apisports-key": API_KEY}, timeout=12)
    return r.json()

print("=" * 60)
print("STEP 1: Fetching all live fixtures...")
live = fetch("/fixtures?live=all")
fixtures = live.get("response", [])
print(f"  Total live fixtures: {len(fixtures)}")

first_half = [f for f in fixtures if f.get("fixture", {}).get("status", {}).get("short") == "1H"]
print(f"  In 1st half (1H): {len(first_half)}")

if not first_half:
    all_statuses = list(set(f.get("fixture",{}).get("status",{}).get("short","?") for f in fixtures))
    print(f"  Statuses found: {all_statuses}")
    print("\nNo 1st half matches right now. Try during match hours.")
    sys.exit(0)

# Take first match
m = first_half[0]
fid  = m["fixture"]["id"]
home = m["teams"]["home"]["name"]
away = m["teams"]["away"]["name"]
min_ = m["fixture"]["status"]["elapsed"]
print(f"\n  Using: {home} vs {away} (ID={fid}, minute={min_}')")

print("\n" + "=" * 60)
print("STEP 2: Checking /odds/live endpoint...")
live_odds = fetch(f"/odds/live?fixture={fid}")
print(f"  Results count: {len(live_odds.get('response', []))}")
print(f"  Errors: {live_odds.get('errors')}")
if live_odds.get("response"):
    entry = live_odds["response"][0]
    print(f"  First entry keys: {list(entry.keys())}")
    bks = entry.get("bookmakers", [])
    print(f"  Bookmakers found: {len(bks)}")
    if bks:
        bk = bks[0]
        print(f"  First bookmaker: {bk.get('name')}")
        bets = bk.get("bets", [])
        print(f"  Bet markets ({len(bets)}):")
        for b in bets[:8]:
            print(f"    - {b.get('name')}: {[v.get('value') for v in b.get('values',[])[:3]]}")
else:
    print("  EMPTY — live odds not available for this fixture")

print("\n" + "=" * 60)
print("STEP 3: Checking /odds endpoint (pre-match/in-play fallback)...")
odds2 = fetch(f"/odds?fixture={fid}")
print(f"  Results count: {len(odds2.get('response', []))}")
if odds2.get("response"):
    for entry in odds2["response"][:2]:
        for bk in entry.get("bookmakers", [])[:2]:
            print(f"  Bookmaker: {bk.get('name')}")
            for bet in bk.get("bets", [])[:5]:
                print(f"    - {bet.get('name')}: {[v.get('value') for v in bet.get('values',[])[:3]]}")
else:
    print("  EMPTY — no pre-match odds either")

print("\n" + "=" * 60)
print("STEP 4: Checking /odds/live/bets to see available markets...")
bets_list = fetch("/odds/live/bets")
print(f"  Available live bet types ({len(bets_list.get('response',[]))}):")
for b in bets_list.get("response", [])[:15]:
    print(f"    id={b.get('id')} name={b.get('name')}")

print("\n" + "=" * 60)
print("STEP 5: Request usage today...")
status = fetch("/status")
reqs = status.get("response", {}).get("requests", {})
print(f"  Used: {reqs.get('current')} / {reqs.get('limit_day')} today")
print("=" * 60)
