"""Local, signed-in review of the inbox worker's SQLite snapshot."""
from contextlib import closing
from datetime import datetime, timezone
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_wtf import FlaskForm
from mail_triage import DATABASE, connect, decision

mail_review = Blueprint("mail_review", __name__, url_prefix="/ai-dashboard/email")
VIEWS = {
    "Important": "category='Important' AND decision=''",
    "Possible spam": "category='Possible spam' AND decision=''",
    "Promotions": "category='Promotions' AND decision=''",
    "Filing": "folder!='' AND disposition IN ('filed','planned','inbox')",
    "Approved": "decision='approved'",
    "Kept": "decision='keep'",
    "All": "1=1",
}


def local_request():
    return (request.remote_addr in ("127.0.0.1", "::1")
            and request.host.split(":")[0] in ("localhost", "127.0.0.1"))


@mail_review.app_context_processor
def dashboard_counts():
    if request.endpoint != "ai_dashboard" or not local_request() or not session.get("ai_logged_in"):
        return {}
    summary = {}
    if DATABASE.exists():
        with closing(connect(DATABASE)) as db:
            summary = dict(db.execute("SELECT name,value FROM settings WHERE name IN ('last_scan','mode','error')"))
            for key in ("Important", "Possible spam", "Promotions", "Approved"):
                summary[key] = db.execute("SELECT count(*) FROM mail WHERE " + VIEWS[key]).fetchone()[0]
    return {"mail_summary": summary}


@mail_review.before_request
def local_owner():
    if not local_request():
        abort(404)
    if not session.get("ai_logged_in"):
        return redirect(url_for("login"))


@mail_review.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@mail_review.route("/", methods=["GET", "POST"])
def inbox():
    view = request.args.get("view", "Important")
    if view not in VIEWS:
        abort(404)
    page = max(1, min(1000000, request.args.get("page", default=1, type=int)))
    form = FlaskForm()
    if not DATABASE.exists():
        if request.method == "POST":
            abort(404)
        return render_template("mail_review.html", settings={})
    with closing(connect(DATABASE)) as db:
        if request.method == "POST":
            if not form.validate_on_submit():
                abort(400)
            changed = decision(db, request.form.get("id"), request.form.get("action"))
            flash("Decision saved." if changed else "This request changed. Check the latest scan.")
            return redirect(url_for(".inbox", view=view, page=page), code=303)
        settings = dict(db.execute("SELECT name,value FROM settings"))
        counts = {key: db.execute("SELECT count(*) FROM mail WHERE " + condition).fetchone()[0]
                  for key, condition in VIEWS.items()}
        rows = db.execute("SELECT * FROM mail WHERE " + VIEWS[view] +
                          " ORDER BY received DESC,id LIMIT 30 OFFSET ?", ((page-1)*30,)).fetchall()
        items = [dict(row, date=datetime.fromtimestamp(row["received"], timezone.utc).strftime("%b %d, %Y"))
                 for row in rows]
    return render_template("mail_review.html", settings=settings, counts=counts,
                           items=items, view=view, page=page, form=form)

