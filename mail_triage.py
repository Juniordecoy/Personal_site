"""Local inbox state. Never import a mailbox connection in the Flask process."""
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from email.utils import parseaddr
from pathlib import Path

from email_agent_analysis import analyze_email
from email_agent_models import EmailMessage

ROOT = Path(__file__).resolve().parent / "private_mail"
DATABASE = ROOT / "inbox.sqlite3"
THRESHOLD = 5
PROTECTED = {"IMPORTANT", "STARRED", "SENT", "DRAFT"}
PREFIX = "Changing Form/Senders/"


def connect(path=DATABASE):
    path.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS mail (
            id TEXT PRIMARY KEY, sender TEXT, subject TEXT, received INTEGER,
            category TEXT, reason TEXT, unread INTEGER, protected INTEGER,
            folder TEXT DEFAULT '', disposition TEXT DEFAULT 'inbox',
            decision TEXT DEFAULT '', seen TEXT);
        CREATE INDEX IF NOT EXISTS sender_index ON mail(sender);
    """)
    return db


def setting(db, key):
    row = db.execute("SELECT value FROM settings WHERE name=?", (key,)).fetchone()
    return row[0] if row else None


def put(db, key, value):
    db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, value))


def classify(msg):
    text = (msg.subject + " " + msg.snippet).casefold()
    flags = set(msg.labels)
    suspicious = re.search(r"\b(claim your prize|lottery winner|verify your wallet|gift card codes|guaranteed payout)\b", text)
    urgent = re.search(r"\b(urgent|asap|important|security alert|verification code|sign.in|password|deadline|action required|appointment|contract|overdue|reply requested)\b", text)
    analysis = analyze_email(msg)
    if flags & PROTECTED:
        return "Important", "Protected Gmail label", True
    if urgent:
        return "Important", "Time-sensitive or account-related language", True
    if suspicious:
        return "Possible spam", "Prize, wallet or payout language", False
    if analysis.category in {"billing", "lead", "priority"}:
        return "Important", analysis.reasoning, True
    if "CATEGORY_PROMOTIONS" in flags or analysis.category == "marketing":
        return "Promotions", "Promotional or subscription signals", False
    return "Routine", "No priority signals detected", False


def address(value):
    try:
        sender = parseaddr(value)[1].lower()
    except (ValueError, IndexError):
        return ""
    return sender if re.fullmatch(r"[a-z0-9._+%-]+@[a-z0-9.-]+\.[a-z]{2,}", sender) else ""


def decision(db, mid, action):
    if action not in ("keep", "approved", "undo"):
        return False
    if action == "undo":
        where = "decision IN ('keep','approved')"
    else:
        where = "decision='' AND disposition IN ('inbox','filed','planned')"
        if action == "approved":
            where += " AND protected=0 AND category IN ('Possible spam','Promotions')"
    with db:
        result = db.execute("UPDATE mail SET decision=? WHERE id=? AND " + where,
                            ("" if action == "undo" else action, mid))
    return result.rowcount == 1


def scan(db, api, apply=False, threshold=THRESHOLD, label_only=False):
    account = api.account().casefold()
    if setting(db, "account") != account:
        raise ValueError("The connected mailbox does not match this local database.")
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    # Finish pagination before changing any inbox labels.
    ids = list(dict.fromkeys(api.inbox_ids()))
    counts = Counter()
    with db:
        for mid in ids:
            record = api.message(mid)
            if not record:
                continue
            msg, received = record
            flags = set(msg.labels)
            if "INBOX" not in flags or flags & {"TRASH", "SPAM", "SENT", "DRAFT"}:
                continue
            sender = address(msg.sender)
            category, reason, protected = classify(msg)
            if sender:
                counts[sender] += 1
            db.execute("""
                INSERT INTO mail(id,sender,subject,received,category,reason,unread,protected,seen)
                VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                category=excluded.category, reason=excluded.reason, unread=excluded.unread,
                protected=excluded.protected, seen=excluded.seen, disposition='inbox', folder='',
                decision=CASE WHEN excluded.protected OR decision='trashed'
                              OR disposition='filed' THEN 'keep' ELSE decision END
                """, (mid, sender, msg.subject[:250], received, category, reason,
                      "UNREAD" in flags, protected, stamp))
        db.execute("""UPDATE mail SET disposition='outside',decision=''
                      WHERE seen<>? AND disposition IN ('inbox','planned')""", (stamp,))
    labels = api.labels()
    for sender, count in counts.items():
        name = PREFIX + sender
        if count < threshold and name not in labels:
            continue
        if apply and name not in labels:
            for parent in ("Changing Form", "Changing Form/Senders", name):
                if parent not in labels:
                    labels[parent] = api.create_label(parent)
        rows = db.execute("SELECT * FROM mail WHERE seen=? AND sender=?", (stamp, sender)).fetchall()
        for row in rows:
            mid = row["id"]
            if row["decision"] == "approved":
                continue
            archive = not (label_only or row["protected"] or row["decision"] or
                           row["category"] == "Possible spam")
            status = "planned" if archive else "inbox"
            if apply:
                current = api.flags(mid)
                if "INBOX" not in current or current & {"TRASH", "SPAM", "SENT", "DRAFT"}:
                    continue
                archive = archive and not current & PROTECTED
                if labels[name] not in current or archive:
                    api.file(mid, labels[name], archive)
                status = "filed" if archive else "inbox"
            with db:
                db.execute("UPDATE mail SET folder=?,disposition=? WHERE id=?",
                           (name, status, mid))
    if apply:
        pending = db.execute("SELECT * FROM mail WHERE decision='approved' AND category IN ('Possible spam','Promotions')").fetchall()
        for row in pending:
            mid = row["id"]
            with db:
                db.execute("BEGIN IMMEDIATE")
                if not db.execute("SELECT 1 FROM mail WHERE id=? AND decision='approved' AND protected=0",
                                  (mid,)).fetchone():
                    continue
                flags = api.flags(mid)
                if not flags or flags & (PROTECTED | {"SPAM","TRASH"}) or (
                        row["disposition"] != "filed" and "INBOX" not in flags) or (
                        row["disposition"] == "filed" and
                        ("INBOX" in flags or labels.get(row["folder"]) not in flags)):
                    db.execute("UPDATE mail SET decision='keep' WHERE id=?", (mid,))
                    continue
                api.trash(mid)
                db.execute("UPDATE mail SET disposition='trash',decision='trashed' WHERE id=?", (mid,))
    with db:
        put(db, "last_scan", stamp)
        put(db, "mode", ("Labels only" if label_only else "Filing") if apply else "Preview")
        put(db, "threshold", str(threshold))
        put(db, "error", "")
    return len(ids)

