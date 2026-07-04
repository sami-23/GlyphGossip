"""JSON flat-file database for GlyphGossip BBS."""
import json
import os
import re
import uuid
import threading
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bbs_data.json")
_LOCK = threading.RLock()


def _now_iso():
    return datetime.now().isoformat(timespec="seconds")


def _load():
    with _LOCK:
        if not os.path.exists(DB_PATH):
            return {"boards": [], "threads": [], "posts": []}
        try:
            with open(DB_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"boards": [], "threads": [], "posts": []}


def _save(db):
    with _LOCK:
        tmp = DB_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(db, f, indent=2)
        os.replace(tmp, DB_PATH)


def init_db():
    with _LOCK:
        db = _load()
        if db.get("boards"):
            return
        seed(db)
        _save(db)


def seed(db):
    now = datetime.now()

    def ago(**kw):
        return (now - timedelta(**kw)).isoformat(timespec="seconds")

    boards_seed = [
        ("General Discussion", "GENRL", "General chatter, off-topic, and hellos"),
        ("Warez & Cracks", "WAREZ", "Software trading (for archival research only, of course)"),
        ("Phreaking", "PHRK", "Blue boxes, red boxes, the tone that shall not be named"),
        ("Retro Gaming", "GAMES", "TradeWars, LORD, MUDs, and DOS classics"),
        ("Hardware Hacking", "HDWR", "Modem tuning, C64 mods, and soldering war stories"),
        ("Announcements", "SYSOP", "Read-only board where the sysops post updates"),
    ]
    boards = []
    for name, tag, desc in boards_seed:
        boards.append({
            "id": str(uuid.uuid4()),
            "name": name,
            "tag": tag,
            "description": desc,
            "created_at": ago(days=180),
        })
    db["boards"] = boards

    threads_seed = [
        (0, "Anyone remember TradeWars 2002?", "SysopDave",
         "Man, I spent 14 hours a day on that game. Sector 1 camping, cabal wars, the works. Anyone still play on remaining nodes?"),
        (0, "Best ASCII art you've seen this month", "PixelWraith",
         "Drop your favorite finds. I'll start: check out the DOOMSAYERS logo pack going around FidoNet."),
        (3, "TradeWars strategies - post yours", "CabalKing",
         "Rule 1: never trust an alien in sector 0. Rule 2: always keep 3 fighters minimum."),
        (3, "LORD (Legend of the Red Dragon) fan club", "RedDragon88",
         "Seth Able is the greatest antagonist of our era. Fight me."),
        (2, "The 2600Hz whistle - myth or memory?", "PhreakMaster",
         "I know Cap'n Crunch popularized it but has anyone actually pulled it off recently?"),
        (1, "Turbo Pascal 5.5 tutorials wanted", "CodeMonk",
         "Learning OOP, need pointers pun intended. Any good BBS-hosted tutorial packs?"),
        (4, "Modem init strings for USR Courier", "CarrierLost",
         "AT&F1&B1&H1&R2&M4 - what am I missing to get clean 14.4k?"),
        (5, "Node upgrades scheduled 03/17", "SysopDave",
         "We're moving to 4 lines. Expect brief downtime Tuesday 0200-0400 EST."),
        (0, "Show me your ANSI logins", "NeonDialer",
         "Just uploaded my new login screen. Cyan gradients + ASCII flames."),
        (3, "MUD servers still worth logging into?", "GrogTheBarbarian",
         "Aardwolf, DiscworldMUD, anywhere else worth the telnet?"),
    ]
    threads = []
    posts = []
    for i, (bidx, title, author, body) in enumerate(threads_seed):
        tid = str(uuid.uuid4())
        pid = str(uuid.uuid4())
        created = ago(days=15 - i, hours=i * 2)
        threads.append({
            "id": tid,
            "board_id": boards[bidx]["id"],
            "title": title,
            "author": author,
            "created_at": created,
            "last_reply_at": created,
            "view_count": 20 + i * 7,
            "pinned": (i == 7),
        })
        posts.append({
            "id": pid,
            "thread_id": tid,
            "author": author,
            "body": body,
            "created_at": created,
            "post_number": 1,
        })

    replies = [
        (0, "PhreakMaster", "Dude YES. Sector 1 camping was an art form."),
        (0, "CabalKing", "I still have my planet lists on a 5.25 floppy."),
        (0, "GhostRider", "TW2002 taught me economics better than college did."),
        (1, "SysopDave", "That DOOMSAYERS pack slaps. Grabbing it now."),
        (2, "PhreakMaster", "Cabal warfare requires TREACHERY. Never forget."),
        (4, "SysopDave", "Verified. Blue box tones still route on legacy switches."),
        (5, "PixelWraith", "TP 5.5 OOP is limited. Grab TP 6 or Delphi 1 if you can."),
        (7, "PhreakMaster", "Understood. I'll drop a mirror during the window."),
        (9, "CabalKing", "Aardwolf is still alive and thriving actually."),
    ]
    for tidx, author, body in replies:
        t = threads[tidx]
        thread_posts = [p for p in posts if p["thread_id"] == t["id"]]
        pn = len(thread_posts) + 1
        created = (datetime.fromisoformat(t["last_reply_at"]) + timedelta(hours=2)).isoformat(timespec="seconds")
        posts.append({
            "id": str(uuid.uuid4()),
            "thread_id": t["id"],
            "author": author,
            "body": body,
            "created_at": created,
            "post_number": pn,
        })
        t["last_reply_at"] = created

    db["threads"] = threads
    db["posts"] = posts


def get_board(board_id):
    db = _load()
    return next((b for b in db["boards"] if b["id"] == board_id), None)


def list_boards():
    db = _load()
    result = []
    for b in db["boards"]:
        threads = [t for t in db["threads"] if t["board_id"] == b["id"]]
        thread_ids = {t["id"] for t in threads}
        post_count = sum(1 for p in db["posts"] if p["thread_id"] in thread_ids)
        last = max((t["last_reply_at"] for t in threads), default=b["created_at"])
        result.append({
            "id": b["id"],
            "name": b["name"],
            "tag": b["tag"],
            "description": b["description"],
            "thread_count": len(threads),
            "post_count": post_count,
            "last_activity": last,
        })
    result.sort(key=lambda x: x["last_activity"], reverse=True)
    return result


def list_threads(board_id, sort="latest"):
    db = _load()
    threads = [t for t in db["threads"] if t["board_id"] == board_id]
    enriched = []
    for t in threads:
        replies = sum(1 for p in db["posts"] if p["thread_id"] == t["id"]) - 1
        enriched.append({
            "id": t["id"],
            "title": t["title"],
            "author": t["author"],
            "created_at": t["created_at"],
            "last_reply_at": t["last_reply_at"],
            "reply_count": max(0, replies),
            "view_count": t.get("view_count", 0),
            "pinned": t.get("pinned", False),
        })
    if sort == "oldest":
        enriched.sort(key=lambda x: x["created_at"])
    elif sort == "most_replies":
        enriched.sort(key=lambda x: x["reply_count"], reverse=True)
    else:
        enriched.sort(key=lambda x: x["last_reply_at"], reverse=True)
    enriched.sort(key=lambda x: not x["pinned"])
    return enriched


def get_thread(thread_id):
    db = _load()
    return next((t for t in db["threads"] if t["id"] == thread_id), None)


def get_thread_full(thread_id, increment_view=False):
    with _LOCK:
        db = _load()
        t = next((x for x in db["threads"] if x["id"] == thread_id), None)
        if not t:
            return None
        if increment_view:
            t["view_count"] = t.get("view_count", 0) + 1
            _save(db)
        board = next((b for b in db["boards"] if b["id"] == t["board_id"]), None)
        posts = [p for p in db["posts"] if p["thread_id"] == thread_id]
        posts.sort(key=lambda p: p["post_number"])
        reply_count = max(0, len(posts) - 1)
        return {
            "thread": {
                "id": t["id"],
                "board_id": t["board_id"],
                "board_name": board["name"] if board else "?",
                "board_tag": board["tag"] if board else "?",
                "title": t["title"],
                "author": t["author"],
                "created_at": t["created_at"],
                "view_count": t.get("view_count", 0),
                "reply_count": reply_count,
                "pinned": t.get("pinned", False),
            },
            "posts": posts,
        }


HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{2,20}$")


def validate_thread(title, author, body):
    if not (3 <= len(title) <= 80):
        return "title must be 3-80 chars"
    if not HANDLE_RE.match(author):
        return "author must be 2-20 alphanumeric/underscore"
    if not (1 <= len(body) <= 2000):
        return "body must be 1-2000 chars"
    return None


def validate_post(author, body):
    if not HANDLE_RE.match(author):
        return "author must be 2-20 alphanumeric/underscore"
    if not (1 <= len(body) <= 2000):
        return "body must be 1-2000 chars"
    return None


def create_thread(board_id, title, author, body):
    with _LOCK:
        db = _load()
        now = _now_iso()
        tid = str(uuid.uuid4())
        thread = {
            "id": tid,
            "board_id": board_id,
            "title": title,
            "author": author,
            "created_at": now,
            "last_reply_at": now,
            "view_count": 0,
            "pinned": False,
        }
        post = {
            "id": str(uuid.uuid4()),
            "thread_id": tid,
            "author": author,
            "body": body,
            "created_at": now,
            "post_number": 1,
        }
        db["threads"].append(thread)
        db["posts"].append(post)
        _save(db)
        return thread, post


def create_post(thread_id, author, body):
    with _LOCK:
        db = _load()
        existing = [p for p in db["posts"] if p["thread_id"] == thread_id]
        pn = len(existing) + 1
        now = _now_iso()
        post = {
            "id": str(uuid.uuid4()),
            "thread_id": thread_id,
            "author": author,
            "body": body,
            "created_at": now,
            "post_number": pn,
        }
        db["posts"].append(post)
        for t in db["threads"]:
            if t["id"] == thread_id:
                t["last_reply_at"] = now
                break
        _save(db)
        return post


def delete_post(post_id):
    with _LOCK:
        db = _load()
        target = next((p for p in db["posts"] if p["id"] == post_id), None)
        if not target:
            return False
        if target["post_number"] == 1:
            tid = target["thread_id"]
            db["posts"] = [p for p in db["posts"] if p["thread_id"] != tid]
            db["threads"] = [t for t in db["threads"] if t["id"] != tid]
        else:
            db["posts"] = [p for p in db["posts"] if p["id"] != post_id]
        _save(db)
        return True


def get_stats():
    db = _load()
    total_posts = len(db["posts"])
    total_threads = len(db["threads"])
    total_boards = len(db["boards"])
    board_post_counts = {}
    for b in db["boards"]:
        tids = {t["id"] for t in db["threads"] if t["board_id"] == b["id"]}
        board_post_counts[b["tag"]] = sum(1 for p in db["posts"] if p["thread_id"] in tids)
    busiest = max(board_post_counts.items(), key=lambda kv: kv[1])[0] if board_post_counts else "-"
    newest_author = "-"
    if db["posts"]:
        newest = max(db["posts"], key=lambda p: p["created_at"])
        newest_author = newest["author"]
    return {
        "total_posts": total_posts,
        "total_threads": total_threads,
        "total_boards": total_boards,
        "active_users_estimate": estimated_users(),
        "newest_post_author": newest_author,
        "busiest_board": busiest,
    }


def estimated_users():
    # deterministic-ish gentle jitter based on minute
    m = datetime.now().minute
    return 4 + (m % 9)