import base64

from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from email_agent_analysis import analyze_email
from email_agent_models import EmailMessage
from email_agent_results import EmailAgentResult
from email_agent_memory import load_email_memory, save_email_memory

from master_agent_models import MasterInboxItem

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

CREDENTIALS_PATH = Path("credentials/google_credentials.json")
TOKEN_PATH = Path("credentials/token.json")

def authenticate_gmail():
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(
            str(TOKEN_PATH),
            SCOPES
        )

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH),
                SCOPES
            )

            creds = flow.run_local_server(port=0)

        TOKEN_PATH.write_text(creds.to_json())

    return build("gmail", "v1", credentials=creds)

def get_recent_messages(limit=5):

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId="me",
        maxResults=limit
    ).execute()

    messages = results.get("messages", [])

    email_messages = []

    for message in messages:

        msg = service.users().messages().get(
            userId="me",
            id=message["id"]
        ).execute()

        headers = msg["payload"].get("headers", [])

        subject = ""
        sender = ""

        for header in headers:
            if header["name"] == "Subject":
                subject = header["value"]

            elif header["name"] == "From":
                sender = header["value"]

        email_messages.append(
            EmailMessage(
                gmail_id=message["id"],
                sender=sender,
                subject=subject,
                snippet=msg.get("snippet", "")
            )
        )

    return email_messages

def process_recent_messages(limit=5):
    memory = load_email_memory()
    seen_gmail_ids = set(memory["processed_gmail_ids"])

    print(f"Email Memory: {len(seen_gmail_ids)} known emails")

    emails = get_recent_messages(limit)

    results = []

    for email in emails:

        if email.gmail_id in seen_gmail_ids:
            continue

        analysis = analyze_email(email)

        result = EmailAgentResult(
            email=email,
            analysis=analysis
        )

        inbox_item = MasterInboxItem(
            source_department="email_agent",
            result=result
        )

        results.append(inbox_item)

        seen_gmail_ids.add(email.gmail_id)

    memory["processed_gmail_ids"] = sorted(seen_gmail_ids)

    save_email_memory(memory)

    print(f"New Emails Processed: {len(results)}")

    return results

if __name__ == "__main__":

    results = process_recent_messages(limit=5)

    for inbox_item in results:

        print("-" * 60)
        print("From:", inbox_item.result.email.sender)
        print("Subject:", inbox_item.result.email.subject)
        print("Category:", inbox_item.result.analysis.category)
        print("Priority:", inbox_item.result.analysis.priority)
        print("Confidence:", inbox_item.result.analysis.confidence)
        print("Reasoning:", inbox_item.result.analysis.reasoning)
        print("Evidence:", inbox_item.result.analysis.supporting_evidence)
        print("Recommended Agent:", inbox_item.result.analysis.recommended_agent)
        print("Recommended Action:", inbox_item.result.analysis.recommended_action)
        print("Suggested Tasks:", inbox_item.result.analysis.suggested_tasks)
