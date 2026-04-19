#!/usr/bin/env python3
"""
Debug step 2 — find exact bet IDs for goals over/under in first half
Run: python3 debug_odds2.py YOUR_API_KEY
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

# Get first live 1H fixture
live = fetch("/fixtures?live=all")
first_half = [f for f in live.get("response",[]) if f.get("fixture",{}).get("status",{}).get("short")=="1H"]
if not first_half:
    print("No 1H matches right now")
    sys.exit(0)

m   = first_half[0]
fid = m["fixture"]["id"]
print(f"Match: {m['teams']['home']['name']} vs {m['teams']['away']['name']} (ID={fid})\n")

# ── ALL live bet IDs: search for any "half" or "goal" related ──
print("STEP A: Scanning all 266 live bet types for 'half' or 'goal' or 'over':")
bets_list = fetch("/odds/live/bets")
for b in bets_list.get("response", []):
    n = (b.get("name") or "").lower()
    if any(kw in n for kw in ["half", "goal", "over", "under", "score", "1h", "ht"]):
        print(f"  id={b['id']:3d}  name={b['name']}")

# ── Try /odds/live with specific bet id ───────────────────────
print("\nSTEP B: Trying /odds/live with bet=5 (Goals Over/Under):")
od = fetch(f"/odds/live?fixture={fid}&bet=5")
print(f"  response count: {len(od.get('response',[]))}")
for entry in od.get("response",[]):
    for bk in entry.get("bookmakers",[])[:3]:
        print(f"  {bk['name']}: {[v.get('value')+'='+str(v.get('odd')) for v in bk.get('bets',[{}])[0].get('values',[])[:6]]}")

# ── Try odds with all values from /odds endpoint ───────────────
print("\nSTEP C: All bet markets from /odds for this fixture:")
odds_data = fetch(f"/odds?fixture={fid}")
for entry in odds_data.get("response",[]):
    for bk in entry.get("bookmakers",[])[:2]:
        print(f"\n  Bookmaker: {bk['name']}")
        for bet in bk.get("bets",[]):
            vals = [v.get("value")+"="+str(v.get("odd")) for v in bet.get("values",[])[:5]]
            print(f"    [{bet.get('id')}] {bet.get('name')}: {vals}")
