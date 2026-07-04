"""GlyphGossip BBS - Flask entry point."""
import os
import time
import json
import queue
import threading
from datetime import datetime
from flask import Flask, jsonify, request, Response, render_template_string

import data

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__,
            static_folder=os.path.join(BASE_DIR, 'static'),
            template_folder=os.path.join(BASE_DIR, 'templates'))
START_TIME = time.time()

# SSE subscribers
SUBSCRIBERS = []
SUB_LOCK = threading.Lock()


def broadcast(event_name, payload):
    dead = []
    with SUB_LOCK:
        for q in SUBSCRIBERS:
            try:
                q.put_nowait((event_name, payload))
            except Exception:
                dead.append(q)
        for d in dead:
            if d in SUBSCRIBERS:
                SUBSCRIBERS.remove(d)


def uptime_str():
    secs = int(time.time() - START_TIME)
    h = secs // 3600
    m = (secs % 3600) // 60
    s = secs % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


# ---------- HTML template (inline) ----------
INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>GlyphGossip BBS // NODE-07</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=VT323&family=Share+Tech+Mono&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
<link rel="stylesheet" href="/static/styles.css">
</head>
<body>
<div class="scanlines"></div>
<div class="crt-flicker"></div>

<header id="bbs-header">
  <pre id="ansi-logo"></pre>
  <div id="header-meta">
    <span class="hm-item">SYS: <span class="c-yellow">GLYPHGOSSIP v2.4</span></span>
    <span class="hm-item">NODE: <span class="c-cyan" id="node-id">NODE-07</span></span>
    <span class="hm-item">DATE: <span class="c-yellow" id="clock-date"></span></span>
    <span class="hm-item">TIME: <span class="c-yellow" id="clock-time"></span></span>
    <span class="hm-item">UPTIME: <span class="c-cyan" id="uptime">00:00:00</span></span>
  </div>
  <div id="tagline">// 300 BAUD // dial-up ready // whispers in the wire //</div>
  <nav id="breadcrumbs">
    <span class="crumb" data-nav="main">MAIN</span>
  </nav>
</header>

<main id="app-main">
  <!-- Board List View -->
  <section id="view-boards" class="view active">
    <div class="panel-flex">
      <div class="panel-main">
        <div class="panel-hdr">
          <span class="c-green">┌── BOARD DIRECTORY ──────────────────────────────────────┐</span>
          <button class="term-btn" id="btn-refresh-boards"><i class="bi bi-arrow-clockwise"></i> REFRESH</button>
        </div>
        <table class="term-table" id="boards-table">
          <thead>
            <tr>
              <th>[TAG]</th><th>BOARD</th><th>DESCRIPTION</th>
              <th class="num">THREADS</th><th class="num">POSTS</th>
              <th class="sortable" id="sort-lastactivity">LAST ACTIVITY <span id="sort-ind">▼</span></th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <aside class="panel-side">
        <div class="side-box">
          <div class="side-title">◆ SYSTEM STATS ◆</div>
          <div class="stat-row">TOTAL POSTS: <span class="c-yellow" id="stat-posts">-</span></div>
          <div class="stat-row">TOTAL THREADS: <span class="c-yellow" id="stat-threads">-</span></div>
          <div class="stat-row">TOTAL BOARDS: <span class="c-yellow" id="stat-boards">-</span></div>
          <div class="stat-row">USERS ONLINE: <span class="c-cyan" id="stat-users">-</span></div>
          <div class="stat-row">UPTIME: <span class="c-cyan" id="stat-uptime">-</span></div>
          <div class="stat-row">BUSIEST: <span class="c-yellow" id="stat-busiest">-</span></div>
        </div>
        <div class="side-box">
          <div class="side-title">◆ LIVE TICKER ◆</div>
          <div id="ticker">
            <div class="ticker-line c-muted">Awaiting transmissions...</div>
          </div>
        </div>
      </aside>
    </div>
  </section>

  <!-- Thread List View -->
  <section id="view-threads" class="view">
    <div class="panel-hdr">
      <div id="threads-title" class="c-cyan">-- BOARD --</div>
      <div class="btn-group">
        <button class="term-btn sort-btn active" data-sort="latest">[LATEST]</button>
        <button class="term-btn sort-btn" data-sort="oldest">[OLDEST]</button>
        <button class="term-btn sort-btn" data-sort="most_replies">[HOT]</button>
        <button class="term-btn c-yellow" id="btn-new-thread"><i class="bi bi-plus-square"></i> NEW THREAD</button>
      </div>
    </div>
    <table class="term-table" id="threads-table">
      <thead>
        <tr>
          <th class="num">#</th><th>SUBJECT</th><th>AUTHOR</th>
          <th class="num">REPLIES</th><th class="num">VIEWS</th><th>LAST REPLY</th>
        </tr>
      </thead>
      <tbody></tbody>
    </table>
  </section>

  <!-- Thread Detail View -->
  <section id="view-thread" class="view">
    <div class="panel-hdr">
      <div>
        <div id="thread-title-detail" class="c-cyan"></div>
        <div id="thread-meta-detail" class="c-muted"></div>
      </div>
      <div class="btn-group">
        <button class="term-btn" id="btn-back-threads"><i class="bi bi-arrow-left"></i> BACK</button>
        <button class="term-btn c-yellow" id="btn-reply"><i class="bi bi-reply"></i> REPLY</button>
      </div>
    </div>
    <div id="posts-container"></div>
  </section>
</main>

<!-- Compose overlay -->
<div id="compose-overlay" class="hidden">
  <div id="compose-box">
    <div class="compose-border">╔════════════ TRANSMIT MESSAGE ════════════╗</div>
    <div id="compose-form">
      <div class="field-row" id="subject-row">
        <label class="c-yellow">SUBJECT:</label>
        <input type="text" id="f-subject" maxlength="80" autocomplete="off">
      </div>
      <div class="field-row">
        <label class="c-yellow">HANDLE:</label>
        <input type="text" id="f-author" maxlength="20" autocomplete="off">
      </div>
      <div class="field-row">
        <label class="c-yellow">MESSAGE:</label>
        <textarea id="f-body" rows="8" maxlength="2000"></textarea>
      </div>
      <div class="compose-footer">
        <span id="char-count">[0/2000]</span>
        <span id="compose-status"></span>
        <button class="term-btn c-yellow" id="btn-transmit"><i class="bi bi-broadcast"></i> TRANSMIT</button>
        <button class="term-btn" id="btn-abort"><i class="bi bi-x-circle"></i> ABORT</button>
      </div>
    </div>
    <div class="compose-border">╚══════════════════════════════════════════╝</div>
  </div>
</div>

<footer id="bbs-footer">
  <span class="c-muted">[F1]HELP  [ESC]CLOSE  --  connection: 2400bps NORAM  --  © 1987 GlyphGossip Systems</span>
</footer>

<script src="/static/app.js"></script>
</body>
</html>
"""


# ---------- Routes ----------
@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/api/boards")
def api_boards():
    boards = data.list_boards()
    return jsonify({
        "boards": boards,
        "total_users": data.estimated_users(),
        "system_uptime": uptime_str(),
    })


@app.route("/api/boards/<board_id>/threads")
def api_board_threads(board_id):
    sort = request.args.get("sort", "latest")
    board = data.get_board(board_id)
    if not board:
        return jsonify({"error": "board not found"}), 404
    threads = data.list_threads(board_id, sort)
    return jsonify({
        "board_id": board_id,
        "board_name": board["name"],
        "board_tag": board["tag"],
        "threads": threads,
    })


@app.route("/api/threads/<thread_id>")
def api_thread(thread_id):
    result = data.get_thread_full(thread_id, increment_view=True)
    if not result:
        return jsonify({"error": "thread not found"}), 404
    return jsonify(result)


@app.route("/api/boards/<board_id>/threads", methods=["POST"])
def api_create_thread(board_id):
    payload = request.get_json(force=True, silent=True) or {}
    title = (payload.get("title") or "").strip()
    author = (payload.get("author") or "").strip()
    body = (payload.get("body") or "").strip()
    err = data.validate_thread(title, author, body)
    if err:
        return jsonify({"error": err}), 400
    board = data.get_board(board_id)
    if not board:
        return jsonify({"error": "board not found"}), 404
    thread, post = data.create_thread(board_id, title, author, body)
    broadcast("new_post", {
        "author": author, "thread_title": title,
        "board_name": board["tag"],
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })
    return jsonify({"thread": thread, "post": post}), 201


@app.route("/api/threads/<thread_id>/posts", methods=["POST"])
def api_create_post(thread_id):
    payload = request.get_json(force=True, silent=True) or {}
    author = (payload.get("author") or "").strip()
    body = (payload.get("body") or "").strip()
    err = data.validate_post(author, body)
    if err:
        return jsonify({"error": err}), 400
    thread = data.get_thread(thread_id)
    if not thread:
        return jsonify({"error": "thread not found"}), 404
    board = data.get_board(thread["board_id"])
    post = data.create_post(thread_id, author, body)
    broadcast("new_post", {
        "author": author, "thread_title": thread["title"],
        "board_name": board["tag"] if board else "?",
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })
    return jsonify(post), 201


@app.route("/api/posts/<post_id>", methods=["DELETE"])
def api_delete_post(post_id):
    ok = data.delete_post(post_id)
    if not ok:
        return jsonify({"error": "not found"}), 404
    return "", 204


@app.route("/api/stats")
def api_stats():
    s = data.get_stats()
    s["uptime_seconds"] = int(time.time() - START_TIME)
    s["uptime_str"] = uptime_str()
    return jsonify(s)


@app.route("/api/activity/stream")
def api_stream():
    def gen():
        q = queue.Queue(maxsize=32)
        with SUB_LOCK:
            SUBSCRIBERS.append(q)
        try:
            yield "retry: 3000\n\n"
            while True:
                try:
                    event_name, payload = q.get(timeout=15)
                    yield f"event: {event_name}\ndata: {json.dumps(payload)}\n\n"
                except queue.Empty:
                    yield ": ping\n\n"
        except GeneratorExit:
            pass
        finally:
            with SUB_LOCK:
                if q in SUBSCRIBERS:
                    SUBSCRIBERS.remove(q)

    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    data.init_db()
    print("GlyphGossip BBS starting on http://0.0.0.0:5000 ...")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)