import re
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from flask import Flask
from email_agent_models import EmailMessage
from mail_review import mail_review
from mail_triage import PREFIX, connect, decision, put, scan
from mail_worker import slot, Gmail, mailbox, ConnectionUnavailable

ADDRESS = "studio@example.org"


class FakeMailbox:
    def __init__(self):
        self.saved = {}
        self.mail = {}
        self.actions = []
        for i in range(5):
            self.add(str(i), "Weekly update")

    def add(self, mid, title, *labels):
        self.mail[mid] = EmailMessage(mid, ADDRESS, title, "", labels=["INBOX","UNREAD",*labels])

    def account(self):
        return "owner@example.org"

    def inbox_ids(self):
        return [k for k in self.mail if "INBOX" in self.flags(k)]

    def message(self, mid):
        return self.mail[mid], 1700000000

    def flags(self, mid):
        return set(self.mail[mid].labels)

    def labels(self):
        return self.saved.copy()

    def create_label(self, name):
        self.actions.append(name)
        self.saved[name] = name
        return name

    def file(self, mid, label, archive):
        self.actions.append(mid)
        self.mail[mid].labels.append(label)
        if archive:
            self.mail[mid].labels.remove("INBOX")

    def trash(self, mid):
        self.actions.append("trash " + mid)
        self.mail[mid].labels = ["TRASH"]


class TestMail(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "fake.sqlite"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)
        self.api = FakeMailbox()
        with self.db:
            put(self.db,"account",self.api.account())

    def test_threshold_and_repeat(self):
        self.api.mail.pop("4")
        scan(self.db,self.api,True)
        self.assertFalse(self.api.actions)
        self.api.add("4","Weekly update")
        scan(self.db,self.api)
        self.assertFalse(self.api.actions)
        scan(self.db,self.api,True)
        self.assertEqual(self.api.flags("1"),{"UNREAD",PREFIX+ADDRESS})
        self.api.add("5","Weekly update")
        scan(self.db,self.api,True)
        self.assertNotIn("INBOX",self.api.flags("5"))
        scan(self.db,self.api,True)
        self.assertEqual(self.api.actions.count(PREFIX+ADDRESS),1)

    def test_protection_and_approval(self):
        self.api.add("a","Invoice")
        self.api.add("b","Weekly update","STARRED")
        self.api.add("c","Newsletter","IMPORTANT")
        self.api.add("d","Claim your prize")
        self.api.add("e","Project estimate")
        scan(self.db,self.api,True)
        for mid in "abcde":
            self.assertIn("INBOX", self.api.flags(mid))
            self.assertIn(PREFIX+ADDRESS,self.api.flags(mid))
        self.assertFalse(decision(self.db,"c","approved"))
        self.assertTrue(decision(self.db,"d","approved"))
        scan(self.db,self.api)
        self.assertNotIn("trash d",self.api.actions)
        scan(self.db,self.api,True)
        scan(self.db,self.api,True)
        self.assertEqual(self.api.actions.count("trash d"),1)

    def test_archive_then_star_or_cancel(self):
        for mid in "xyz":
            self.api.add(mid,"Newsletter")
        scan(self.db,self.api,True)
        for mid in "xyz":
            self.assertTrue(decision(self.db,mid,"approved"))
        self.api.mail["x"].labels.append("STARRED")
        self.assertTrue(decision(self.db,"y","undo"))
        scan(self.db,self.api,True)
        self.assertEqual([a for a in self.api.actions if a.startswith("trash")],["trash z"])

    def test_preview_keep_and_labels(self):
        scan(self.db,self.api)
        self.assertTrue(decision(self.db,"1","keep"))
        scan(self.db,self.api,True,label_only=True)
        self.assertEqual(len(self.api.inbox_ids()),5)
        scan(self.db,self.api,True)
        self.assertEqual(self.api.inbox_ids(),["1"])

    def test_wrong_account(self):
        put(self.db,"account","other@example.org")
        with self.assertRaises(ValueError):
            scan(self.db,self.api,True)
        self.assertFalse(self.api.actions)

    @unittest.skipUnless(__import__("sys").platform == "win32", "Windows worker")
    def test_missing_windows_connection(self):
        with patch("keyring.backends.Windows.WinVaultKeyring") as vault:
            vault.return_value.get_password.return_value = None
            with self.assertRaisesRegex(ConnectionUnavailable, "Windows session"):
                mailbox(self.db)

    def test_clock(self):
        times=[slot(datetime(2026,12,13,h,59)) for h in range(24)]
        self.assertEqual([t[-2:] for t in times],sum(([s]*6 for s in ["00","06","12","18"]),[]))

    def test_pages(self):
        from unittest.mock import Mock
        api = Gmail.__new__(Gmail)
        api.messages = Mock()
        api.messages.list.return_value.execute.side_effect = [
            {"messages":[{"id":"1"}],"nextPageToken":"next"},{"messages":[{"id":"2"}]}]
        self.assertEqual(list(api.inbox_ids()),["1","2"])
        self.assertEqual(api.messages.list.call_args.kwargs["pageToken"],"next")

    def test_dashboard(self):
        self.api.add("m","Newsletter <script>bad()</script>")
        scan(self.db,self.api)
        app = Flask(__name__)
        app.secret_key="test-only"
        app.register_blueprint(mail_review)
        app.add_url_rule("/login","login",lambda: "")
        app.add_url_rule("/logout","logout",lambda: "")
        from flask import render_template
        app.add_url_rule("/", "home", lambda: "")
        app.add_url_rule("/ai-dashboard","ai_dashboard",lambda: render_template(
            "ai_dashboard.html", agents=[], tools=[], email_tools=[], email_workflow={},
            tasks=[], review_queue=[], events=[], system_state={}, agent_locations={}))
        url="/ai-dashboard/email/?view=Promotions"
        with patch("mail_review.DATABASE",self.path), app.test_client() as client:
            self.assertEqual(client.get(url).location,"/login")
            with client.session_transaction() as session:
                session["ai_logged_in"]=True
            self.assertEqual(client.get(url,base_url="https://example.org").status_code,404)
            self.assertIn(b'Open email agent',client.get('/ai-dashboard').data)
            self.assertIn(b'view=Promotions',client.get('/ai-dashboard').data)
            response=client.get(url)
            self.assertEqual(response.status_code,200)
            self.assertNotIn(b"<script>bad",response.data)
            token=re.search(rb'name="csrf_token"[^>]*value="([^"]+)"',response.data)[1].decode()
            data={"id":"m","action":"approved"}
            self.assertEqual(client.post(url,data=data).status_code,400)
            self.assertEqual(client.post(url,data=dict(data,csrf_token=token)).status_code,303)
            self.assertIn(b"Undo decision",client.get("/ai-dashboard/email/?view=Approved").data)
            self.assertFalse(self.api.actions)


if __name__ == "__main__":
    unittest.main()

