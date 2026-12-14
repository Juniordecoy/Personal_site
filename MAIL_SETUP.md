# Changing Form Digital · Gmail worker

Use the PyCharm terminal in the personal-site project on Windows. Run each stage separately. The original read-only integration stays in place. This worker has its own Google authorization.

## 1. Connect

```powershell
.\.venv\Scripts\python.exe -m pip install google-api-python-client google-auth-oauthlib google-auth-httplib2 keyring tzdata
.\.venv\Scripts\python.exe mail_worker.py connect
```

Use a Google Cloud **Desktop app** OAuth client for a project with the Gmail API enabled. Keep the client JSON outside the repository. Enter your primary Gmail address and the full path to the client JSON at the hidden prompt. The path will not echo. Choose the same account in Google's browser window. Never paste secrets into chat. The worker stores its separate grant in Windows Credential Manager under Changing Form Mail. Reconnect using the same command if Google authorization expires.

## 2. Preview

```powershell
.\.venv\Scripts\python.exe mail_worker.py preview
```

This scans the inbox without changing Gmail. Run the full site in PyCharm and sign in locally. Open Automation HQ → Inbox review → Open email agent. The default address is http://127.0.0.1:5000/ai-dashboard/email/ . Use your own port if different. The worker and website must share the same project folder. The review screen is restricted to a signed-in local browser. Use a private Windows account. The database under private_mail stores unencrypted sender addresses, subjects, dates, message IDs and decisions. It is excluded from Git. No message bodies or attachments are stored.

Review the Filing tab before enabling changes. The first scan can take time because it checks every inbox page. The agent uses Gmail labels, headers and available snippets. It does not mark messages as read. Suggested importance and spam can be wrong. Keep exempts a message from future automatic archiving and Trash. It does not restore an already filed message. Move a filed message back to Inbox in Gmail to restore it.

## 3. Enable filing

```powershell
.\.venv\Scripts\python.exe mail_worker.py watch
```

This processes the current six-hour slot immediately if it has not already run. Subsequent checks run at midnight, 6 AM, noon and 6 PM in America/New_York. Keep the terminal open and computer awake. Ctrl+C stops the worker. After downtime it catches up once for the current slot. It does not install a Windows background service. Restart watch after a reboot. Use once instead of watch for one filing run.

At five inbox messages from one exact sender, the worker creates a nested Gmail label under Changing Form/Senders. Existing labels persist as the sender list. Routine mail and promotions are archived. Important, starred, suspicious and kept messages retain Inbox. Sent messages, drafts and existing Spam and Trash are skipped. Manually created matching labels also qualify. To apply labels without archiving, append --label-only to watch or once. Approved Trash decisions still run in this mode.

For possible spam and promotions only, open the original in Gmail before selecting Request Trash and confirming. Undo under Approved before the next filing run to cancel. The worker uses Gmail Trash only. It never permanently deletes, sends, replies or unsubscribes. Restore a trashed message in Gmail if needed. Counts reflect the local review history, including previously filed items. The worker scans the inbox, not the entire archived mailbox.

## Offline tests

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v test_mail_triage
```

