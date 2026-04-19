# EdgeScout — Live Betting Intelligence

Real-time first-half goal prediction powered by API-Football + Claude AI.

## Setup (2 minutes)

### 1. Prerequisites
- Python 3 (already on Mac/Linux; Windows: python.org)
- An API-Football key (free at dashboard.api-football.com)

### 2. Run the proxy
The proxy routes browser requests through your machine, bypassing CORS restrictions.

```bash
cd edgescout
python proxy.py YOUR_API_FOOTBALL_KEY
```

You'll see:
```
╔══════════════════════════════════════════╗
║         EdgeScout Proxy Server           ║
╠══════════════════════════════════════════╣
║  API Key : ...abc123                     
║  Port    : 8000                          
║  Open    : http://localhost:8000         
╚══════════════════════════════════════════╝
```

### 3. Open the app
Navigate to: **http://localhost:8000**

The app auto-connects and fetches all live 1st half matches.

---

## How it works

```
Browser (index.html)
    │
    │  fetch('/api/fixtures?live=all')
    ▼
proxy.py  (localhost:8000)
    │
    │  GET v3.football.api-sports.io/fixtures?live=all
    │  Header: x-apisports-key: YOUR_KEY
    ▼
API-Football servers
    │
    │  JSON response (live matches, stats, events)
    ▼
proxy.py  (adds CORS headers)
    │
    ▼
Browser renders matches + runs Poisson model
```

---

## API Request budget (free plan: 100/day)

Per refresh cycle (every 60s):
- 1 request: `/fixtures?live=all`  — all live matches
- Up to 6 × 2 requests: stats + events per match = 12
- **Total: ~13 requests per cycle**

With 100 req/day free, you can run ~7 full refresh cycles.
**Tip: reduce the interval or limit to fewer matches on match day.**

---

## What stats the model uses

| API-Football field    | Model input         | Weight |
|-----------------------|---------------------|--------|
| Dangerous Attacks     | dangR ratio         | 35%    |
| Shots on Goal         | shotAdv             | 30%    |
| Attacks               | attR ratio          | 20%    |
| Ball Possession       | posR                | 15%    |
| Time remaining        | timeFactor          | multiplier |

The Poisson λ determines P(goal ≥ 1) = 1 − e^(−λ)

---

## Adding live odds (paid plan)

Uncomment in index.html's `apiFetch` section:
```js
const od = await apiFetch(`/odds/live?fixture=${fid}`);
// parse htOver from od.response
```

This enables the edge calculation vs market.

---

## Files

```
edgescout/
  proxy.py     ← run this first
  index.html   ← the app (served by proxy)
  README.md    ← this file
```
