# 📟 GlyphGossip — *A whisper on the wire since 1987*

> Relive the golden age of dial-up BBSs, right inside your terminal.

---

## 📖 Description

**GlyphGossip** is a retro BBS-style message board that runs entirely in your browser — rendered with authentic 1980s terminal aesthetics, complete with glowing green phosphor text, CRT scanlines, and an animated ASCII art header. Threaded conversations are stored in a lightweight JSON flat-file database, so there's zero setup overhead and no external database required. Watch the live ASCII activity ticker pulse new posts in real time as you navigate boards, start threads, and post messages — all dripping with that unmistakable 2400-baud nostalgia.

---

## ✨ Features

- 🖥️ **Full CRT aesthetic** — scanline overlay, phosphor glow, flicker animations, and a VT323 monospace font that screams 1987
- 🎨 **ANSI-art ASCII logo** — a hand-crafted block-letter header rendered in pure HTML/CSS
- 📋 **Multi-board message system** — browse topic boards (General, Warez, Phreaking, Retro Gaming, and more) just like a real BBS
- 🧵 **Threaded conversations** — nested replies keep discussions organized under parent threads
- 💾 **JSON flat-file database** — no SQL, no migrations — data lives in a single `bbs_data.json` file with atomic writes
- ⚡ **Live activity ticker via SSE** — new posts scroll in real time using Server-Sent Events without any polling
- 🕐 **Live uptime clock** — the server node displays a real-time uptime counter just like a real BBS sysop panel
- 🔀 **Sortable thread lists** — sort by latest activity, post count, or creation date
- 🆔 **UUID-keyed records** — every board, thread, and post gets a collision-safe UUID
- 🌱 **Auto-seeded database** — fresh install? GlyphGossip seeds realistic sample content automatically on first run

---

## 🚀 Installation & Running

Make sure you have **Python 3.9+** installed, then follow these steps:

```bash
# 1. Clone the repository
git clone https://github.com/sami-23/GlyphGossip.git
cd GlyphGossip

# 2. (Recommended) Create and activate a virtual environment
python -m venv venv
source venv/bin/activate       # macOS / Linux
venv\Scripts\activate          # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
python server.py
```

Then open your browser and navigate to:

```
http://localhost:5000
```

You should see:

```
Server started OK on :5000
```

> **Tip:** No database setup needed — `bbs_data.json` is created and seeded automatically on first launch.

---

## 🛠️ Tech Stack

| Technology | Role |
|---|---|
| [Flask](https://flask.palletsprojects.com/) | Web framework & SSE event streaming |
| [Blessed](https://blessed.readthedocs.io/) | Terminal capability handling |
| [VT323 / Share Tech Mono](https://fonts.google.com/) | Retro monospace fonts via Google Fonts |
| `json` (stdlib) | Flat-file database storage with atomic writes |
| `uuid` (stdlib) | Collision-safe unique IDs for all records |
| `datetime` (stdlib) | Timestamps, uptime tracking, and seed data generation |
| `threading` (stdlib) | Thread-safe SSE subscriber management |
| Vanilla JS + SSE | Real-time live activity ticker on the client |
| CSS Custom Properties | Phosphor green CRT color theming |
| Bootstrap Icons | UI iconography |

---

## 📸 Screenshot

![Screenshot](screenshot.png)

---

## 🙌 Credits

Built by **Sami Malik** using **Claude** (Anthropic) + **GPT-4o** (OpenAI) via [Project Factory](https://github.com/sami-23)