# WARROOM

A browser-based real-time strategy game foundation with separate 2D and WebGL 3D map views.

## Included in this build
- Flask web app with account registration and sign-in (passwords hashed with Werkzeug).
- SQLite-backed player accounts, coins, XP, levels, inventory and achievements.
- Starter inventory for new accounts.
- 70-unit shop catalogue and unit hints.
- Room creation and joining by five-character code (up to 50 seats).
- Ready-up lobby and a 30-minute match clock.
- Shared room state, team assignment, loadout validation, territory claiming and headquarters-capture / withdrawal / timer victory handling.
- Separate 2D strategic map and interactive WebGL 3D terrain map (rotate by dragging; zoom by scrolling; select regions).
- Responsive desktop/mobile interface.
- Render deployment configuration.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Create two accounts in separate browsers or an incognito window to test a basic multiplayer room.

The 3D renderer loads Three.js from jsDelivr, so the 3D view needs an internet connection and WebGL support.

## Deploy to Render
1. Create a GitHub repository named `WARROOM`.
2. Upload all files and folders in this project (not the ZIP itself).
3. In Render, create a new Web Service and connect the repository.
4. Render detects `render.yaml`. If entering settings manually:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
5. Add a persistent disk and set `DATABASE_PATH` to a file on that disk before treating accounts as persistent. Without a persistent disk, SQLite data may reset on redeploy.
6. Deploy and open the Render URL.

## Important status and limitations
This is a playable first MVP / development foundation, not a finished public competitive service. It includes working account, shop, inventory, room, territory and map flows, but it has not been load-tested or independently QA-tested in a live deployment. Room updates use HTTP polling and SQLite, not a low-latency authoritative multiplayer engine. One server instance is assumed. A real public 50-player launch still needs load testing, CSRF and rate-limit protections, durable match-state handling, reconnection handling, moderation/reporting, stronger economy validation, anti-cheat work, and balance testing. The current maps are procedural variations of a 12-region board rather than 50 individually hand-designed battlefields. The 3D renderer needs WebGL and an internet connection to load Three.js. Do not collect real payments or sell coins in this build.
