"""轻量 Web 聊天界面（Flask）。"""
from __future__ import annotations

import uuid
from typing import Any

from flask import Flask, jsonify, render_template_string, request

from .agent import Agent
from .config import BASELINE_DATE, DB_PATH, MODEL, OFFLINE
from .db import init_db

app = Flask(__name__)
SESSIONS: dict[str, Agent] = {}

PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>StudyAgent · 学习助理</title>
<style>
  :root { --ink:#1f2328; --muted:#6b7280; --line:#e5e7eb; --brand:#2563eb; --bg:#f7f8fa; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
         background:var(--bg); color:var(--ink); }
  header { padding:16px 24px; background:#fff; border-bottom:1px solid var(--line);
           display:flex; align-items:baseline; gap:12px; }
  header h1 { font-size:17px; margin:0; }
  header .meta { color:var(--muted); font-size:12px; }
  .badge { font-size:11px; padding:2px 8px; border-radius:99px; border:1px solid var(--line); }
  .badge.offline { color:#b45309; border-color:#fcd34d; background:#fffbeb; }
  .badge.online { color:#047857; border-color:#6ee7b7; background:#ecfdf5; }
  main { max-width: 900px; margin: 0 auto; padding: 20px 16px 120px; }
  .msg { margin: 12px 0; display:flex; gap:10px; }
  .msg .who { width:44px; flex:none; font-size:12px; color:var(--muted); padding-top:6px; }
  .bubble { background:#fff; border:1px solid var(--line); border-radius:10px;
            padding:10px 14px; line-height:1.65; flex:1; }
  .msg.user .bubble { background:#eef4ff; border-color:#dbe7ff; white-space:pre-wrap; }
  .bubble p { margin:4px 0; }
  .bubble ul, .bubble ol { margin:4px 0 4px 22px; padding:0; }
  .bubble table { border-collapse:collapse; margin:6px 0; font-size:13px; }
  .bubble th, .bubble td { border:1px solid var(--line); padding:4px 8px; text-align:left; }
  .bubble th { background:#f3f4f6; font-weight:600; }
  .bubble .md-h { font-weight:600; margin:8px 0 4px; }
  .bubble code { background:#f3f4f6; padding:1px 4px; border-radius:4px; font-size:12.5px; }
  form { position:fixed; left:0; right:0; bottom:0; background:#fff; border-top:1px solid var(--line);
         padding:12px 16px; }
  .inner { max-width:900px; margin:0 auto; display:flex; gap:10px; }
  input[type=text] { flex:1; padding:11px 14px; border:1px solid var(--line); border-radius:8px;
                     font-size:14px; }
  button { padding:11px 18px; border:0; border-radius:8px; background:var(--brand); color:#fff;
           font-size:14px; cursor:pointer; }
  button.ghost { background:#fff; color:var(--ink); border:1px solid var(--line); }
  .confirm { margin:10px 0 0; padding:12px; border:1px dashed #f59e0b; border-radius:10px;
             background:#fffbeb; }
  .confirm b { color:#b45309; }
  .confirm .row { margin-top:8px; display:flex; gap:8px; }
  details { margin-top:8px; font-size:12px; color:var(--muted); }
  pre { background:#0f172a; color:#e2e8f0; padding:10px; border-radius:8px; overflow:auto;
        font-size:12px; line-height:1.5; }
</style>
</head>
<body>
<header>
  <h1>StudyAgent · 学习助理</h1>
  <span class="meta">基准日 {{ today }} · 模型 {{ model }}</span>
  <span class="badge {{ 'offline' if offline else 'online' }}">{{ 'offline 模式' if offline else 'LLM 在线' }}</span>
</header>
<main id="chat">
  <div class="msg bot"><div class="who">Agent</div><div class="bubble">你好，我可以查询作业截止日期、查看待办、生成学习计划，并在你确认后创建待办。试试：
“我下周有哪些作业？帮我制定计划，每天 2 小时。”</div></div>
</main>
<form id="f">
  <div class="inner">
    <input id="q" type="text" autocomplete="off" placeholder="用自然语言提问，例如：下周有哪些作业到期？">
    <button type="submit" id="send">发送</button>
  </div>
</form>
<script>
let sid = localStorage.getItem('sid') || '';
const chat = document.getElementById('chat');
function esc(s) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
function inline(s) {
  return s.replace(/`([^`]+)`/g, '<code>$1</code>')
          .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
}
function splitRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(s => s.trim());
}
/* 极简 Markdown 渲染（先转义再做标签，避免模型输出注入 HTML） */
function mdToHtml(text) {
  const lines = esc(text).split(/\r?\n/);
  const out = [];
  let list = null, i = 0;
  const closeList = () => { if (list) { out.push('</' + list + '>'); list = null; } };
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { closeList(); i++; continue; }
    if (/^\s*\|.*\|\s*$/.test(line) && i + 1 < lines.length && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
      closeList();
      const head = splitRow(line);
      i += 2;
      const body = [];
      while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) { body.push(splitRow(lines[i])); i++; }
      out.push('<table><thead><tr>' + head.map(c => '<th>' + inline(c) + '</th>').join('') +
               '</tr></thead><tbody>' + body.map(r => '<tr>' +
               r.map(c => '<td>' + inline(c) + '</td>').join('') + '</tr>').join('') + '</tbody></table>');
      continue;
    }
    const h = line.match(/^\s*#{1,3}\s+(.*)$/);
    if (h) { closeList(); out.push('<div class="md-h">' + inline(h[1]) + '</div>'); i++; continue; }
    const ul = line.match(/^\s*[-*]\s+(.*)$/);
    const ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (ul || ol) {
      const want = ul ? 'ul' : 'ol';
      if (list !== want) { closeList(); out.push('<' + want + '>'); list = want; }
      out.push('<li>' + inline((ul || ol)[1]) + '</li>');
      i++; continue;
    }
    closeList();
    out.push('<p>' + inline(line) + '</p>');
    i++;
  }
  closeList();
  return out.join('');
}
function add(who, text, data) {
  const wrap = document.createElement('div');
  wrap.className = 'msg ' + (who === 'user' ? 'user' : 'bot');
  wrap.innerHTML = '<div class="who">' + (who === 'user' ? '我' : 'Agent') + '</div><div class="bubble"></div>';
  const bubble = wrap.querySelector('.bubble');
  if (who === 'user') { bubble.textContent = text; } else { bubble.innerHTML = mdToHtml(text); }
  if (data) bubble.appendChild(data);
  chat.appendChild(wrap);
  window.scrollTo(0, document.body.scrollHeight);
  return wrap;
}
function confirmBox(p) {
  const box = document.createElement('div');
  box.className = 'confirm';
  box.innerHTML = '<b>待创建待办</b><br>标题：' + p.title + '<br>课程：' + p.course +
                  '<br>截止：' + p.due_at + '<br>优先级：' + p.priority;
  const row = document.createElement('div');
  row.className = 'row';
  const ok = document.createElement('button'); ok.textContent = '确认创建';
  const no = document.createElement('button'); no.textContent = '取消'; no.className = 'ghost';
  ok.onclick = () => doConfirm(p.token, true, box);
  no.onclick = () => doConfirm(p.token, false, box);
  row.append(ok, no); box.appendChild(row);
  return box;
}
async function doConfirm(token, accept, box) {
  const r = await fetch('/api/confirm', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({session_id: sid, token: token, accept: accept})});
  const d = await r.json();
  box.remove();
  add('bot', d.reply);
}
document.getElementById('f').onsubmit = async (e) => {
  e.preventDefault();
  const q = document.getElementById('q');
  const text = q.value.trim(); if (!text) return;
  q.value = '';
  add('user', text);
  const r = await fetch('/api/chat', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({session_id: sid, message: text})});
  const d = await r.json();
  sid = d.session_id; localStorage.setItem('sid', sid);
  const extra = d.pending ? confirmBox(d.pending) : null;
  add('bot', d.reply, extra);
};
</script>
</body>
</html>"""


@app.get("/")
def index():
    return render_template_string(PAGE, today=BASELINE_DATE, model=MODEL,
                                  offline=OFFLINE)


def _agent(session_id: str) -> tuple[str, Agent]:
    if not session_id or session_id not in SESSIONS:
        session_id = uuid.uuid4().hex[:8]
        SESSIONS[session_id] = Agent(session_id=session_id)
    return session_id, SESSIONS[session_id]


@app.post("/api/chat")
def api_chat():
    data = request.get_json(force=True) or {}
    sid, agent = _agent(data.get("session_id", ""))
    result = agent.chat(data.get("message", ""))
    return jsonify({"session_id": sid, **result})


@app.post("/api/confirm")
def api_confirm():
    data = request.get_json(force=True) or {}
    sid, agent = _agent(data.get("session_id", ""))
    result = agent.confirm(data.get("token", ""), bool(data.get("accept", True)))
    return jsonify({"session_id": sid, **result})


@app.get("/api/trace/<sid>")
def api_trace(sid: str):
    agent = SESSIONS.get(sid)
    return jsonify({"session_id": sid, "trace": agent.trace if agent else []})


def main() -> None:
    init_db()
    print(f"StudyAgent running at http://127.0.0.1:5001  (db={DB_PATH}, offline={OFFLINE})")
    app.run(host="127.0.0.1", port=5001, debug=False)


if __name__ == "__main__":
    main()
