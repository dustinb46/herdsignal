#!/usr/bin/env python3
"""Hand the newest HerdSignal issue to Kit as an email broadcast.

Runs in the publish workflow after build.py, which writes docs/email/latest.json.
Standard library only.

It does nothing (and exits 0) unless all of these hold:
  - the KIT_API_KEY secret is set in the repository;
  - the newest issue is dated today in Central time, so a re-run or a late
    rebuild never mails an old issue;
  - Kit has no broadcast with the same subject yet, so it sends at most once.

KIT_MODE (a repository variable, not a secret) picks what it does:
  draft  (default) saves the broadcast as a draft in Kit. Nothing is sent.
         Use this for the first days to check how the email looks.
  send   schedules it kit_send_delay_minutes from now (config.json, default 30),
         which leaves time to cancel it in Kit.
With no subscriber filter the broadcast goes to all subscribers, per Kit's API docs.
"""
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
API = "https://api.kit.com/v4"


def kit(method, path, key, body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"X-Kit-Api-Key": key, "Accept": "application/json",
                 "Content-Type": "application/json", "User-Agent": "herdsignal-publisher"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as err:
        sys.exit(f"Kit {method} {path} failed: {err.code} {err.read().decode(errors='replace')[:500]}")


def already_there(key, subject):
    cursor = None
    for _ in range(5):   # newest 250 broadcasts is plenty
        q = "/broadcasts?per_page=50" + (f"&after={cursor}" if cursor else "")
        data = kit("GET", q, key)
        if any(b.get("subject") == subject for b in data.get("broadcasts", [])):
            return True
        page = data.get("pagination", {})
        if not page.get("has_next_page"):
            return False
        cursor = page.get("end_cursor")
    return False


def main():
    key = os.environ.get("KIT_API_KEY", "").strip()
    if not key:
        print("send_kit: no KIT_API_KEY secret, skipping email")
        return
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    mail = json.loads((ROOT / "docs" / "email" / "latest.json").read_text(encoding="utf-8"))
    today = dt.datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
    if mail["date"] != today and os.environ.get("KIT_FORCE_DATE") != mail["date"]:
        print(f"send_kit: newest issue is {mail['date']}, not today ({today}), skipping email")
        return
    if already_there(key, mail["subject"]):
        print(f"send_kit: Kit already has '{mail['subject']}', skipping")
        return
    mode = os.environ.get("KIT_MODE", "draft").strip().lower()
    send_at = None
    if mode == "send":
        delay = int(cfg.get("kit_send_delay_minutes", 30))
        send_at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=delay)).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = {"subject": mail["subject"], "preview_text": mail["preview"], "content": mail["html"],
            "description": f"HerdSignal {mail['date']}", "public": False, "send_at": send_at}
    if cfg.get("kit_template_id"):
        body["email_template_id"] = int(cfg["kit_template_id"])
    made = kit("POST", "/broadcasts", key, body).get("broadcast", {})
    when = f"scheduled for {send_at}" if send_at else "saved as a draft (KIT_MODE is not 'send')"
    print(f"send_kit: broadcast {made.get('id')} {when}")


if __name__ == "__main__":
    main()
