"""Run locally in a separate process. No Gmail activity on import or Flask startup."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime
from getpass import getpass
import os
import time
from zoneinfo import ZoneInfo

from mail_triage import ROOT, THRESHOLD, connect, put, scan, setting
from email_agent_models import EmailMessage

SCOPE = "https://www.googleapis.com/auth/gmail.modify"
SERVICE = "Changing Form Mail"
ZONE = "America/New_York"


def slot(now):
    return now.strftime("%Y-%m-%d") + f"-{(now.hour // 6) * 6:02}"


class Gmail:
    def __init__(self, credentials):
        from googleapiclient.discovery import build
        self.users = build("gmail", "v1", credentials=credentials, cache_discovery=False).users()
        self.messages = self.users.messages()

    def account(self):
        return self.users.getProfile(userId="me", fields="emailAddress").execute()["emailAddress"]

    def inbox_ids(self):
        token = None
        while True:
            page = self.messages.list(userId="me", labelIds=["INBOX"], maxResults=500,
                                      pageToken=token).execute(num_retries=3)
            for message in page.get("messages", []):
                yield message["id"]
            token = page.get("nextPageToken")
            if not token:
                break

    def get(self, mid, **kwargs):
        from googleapiclient.errors import HttpError
        try:
            return self.messages.get(userId="me", id=mid, **kwargs).execute(num_retries=3)
        except HttpError as exc:
            if exc.resp.status != 404:
                raise
            return None

    def message(self, mid):
        data = self.get(mid, format="metadata", metadataHeaders=["From", "Subject"],
                        fields="labelIds,internalDate,snippet,payload(headers)")
        if data is None:
            return None
        headers = {h["name"].lower(): h["value"] for h in data.get("payload", {}).get("headers", [])}
        return (EmailMessage(mid, headers.get("from", ""), headers.get("subject", ""),
                             data.get("snippet", ""), labels=data.get("labelIds", [])),
                int(data.get("internalDate", 0)) // 1000)

    def flags(self, mid):
        return set((self.get(mid, format="minimal", fields="labelIds") or {}).get("labelIds", []))

    def labels(self):
        result = self.users.labels().list(userId="me").execute(num_retries=3)
        return {label["name"]: label["id"] for label in result.get("labels", [])}

    def create_label(self, name):
        return self.users.labels().create(userId="me", body={"name": name}).execute()["id"]

    def file(self, mid, label, archive):
        body = {"addLabelIds": [label]}
        if archive:
            body["removeLabelIds"] = ["INBOX"]
        self.messages.modify(userId="me", id=mid, body=body).execute()

    def trash(self, mid):
        self.messages.trash(userId="me", id=mid).execute()


def authorize(db):
    from google_auth_oauthlib.flow import InstalledAppFlow
    from keyring.backends.Windows import WinVaultKeyring
    vault = WinVaultKeyring()
    expected = input("Gmail address to connect: ").strip().casefold()
    if not expected or setting(db, "account") not in (None, expected):
        raise ValueError("Account mismatch")
    path = getpass("Path to your Google Desktop OAuth client JSON (hidden): ").strip().strip('"')
    flow = InstalledAppFlow.from_client_secrets_file(path, scopes=[SCOPE])
    creds = flow.run_local_server(host="127.0.0.1", port=0, prompt="consent",
                                  access_type="offline", authorization_prompt_message="")
    if not creds.refresh_token or Gmail(creds).account().casefold() != expected:
        raise ValueError("Wrong account or no offline permission")
    vault.set_password(SERVICE, expected, creds.to_json(strip=["token", "expiry"]))
    with db:
        put(db, "account", expected)
    print("Connected. Run preview before enabling filing.")


class ConnectionUnavailable(RuntimeError):
    """The current Windows session cannot use the saved Gmail connection."""


def mailbox(db):
    import json
    from google.oauth2.credentials import Credentials
    from keyring.backends.Windows import WinVaultKeyring
    account = setting(db, "account")
    if not account:
        raise RuntimeError("Connect first")
    saved = WinVaultKeyring().get_password(SERVICE, account)
    if not saved:
        raise ConnectionUnavailable(
            "Gmail connection unavailable in this Windows session. "
            "Run the worker in the same PyCharm terminal that completed connect."
        )
    return Gmail(Credentials.from_authorized_user_info(json.loads(saved), [SCOPE]))


@contextmanager
def worker_lock():
    import msvcrt
    ROOT.mkdir(exist_ok=True)
    with (ROOT / "worker.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        yield


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["connect", "preview", "once", "watch"])
    parser.add_argument("--threshold", type=int, default=THRESHOLD)
    parser.add_argument("--label-only", action="store_true")
    args = parser.parse_args()
    if args.threshold < 2:
        parser.error("Choose a threshold of at least two messages.")
    with worker_lock(), closing(connect()) as db:
        if args.command == "connect":
            authorize(db)
            return
        apply = args.command != "preview"
        if not setting(db, "account"):
            parser.error("Run connect first.")
        if apply and not setting(db, "last_scan"):
            parser.error("Run preview first.")
        zone = ZoneInfo(ZONE)
        while True:
            now = datetime.now(zone)
            current = slot(now)
            if args.command == "watch" and setting(db, "slot") == current:
                time.sleep(20)
                continue
            try:
                count = scan(db, mailbox(db), apply, args.threshold, args.label_only)
                if apply:
                    with db:
                        put(db, "slot", current)
                print(f"{now:%Y-%m-%d %H:%M %Z} | {count} inbox messages checked.", flush=True)
            except ConnectionUnavailable:
                # A different Windows session may still have a working connection.
                raise
            except Exception as error:
                with db:
                    put(db, "error", type(error).__name__)
                if args.command != "watch":
                    raise
                print("Scan interrupted. Check your connection or reconnect. Retrying in 15 minutes.", flush=True)
                time.sleep(900)
            if args.command != "watch":
                return


if __name__ == "__main__":
    try:
        main()
    except ConnectionUnavailable as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f"{type(error).__name__}: check packages, Windows account, OAuth setup and worker lock.") from None

