from email_agent_models import EmailMessage, EmailAnalysis

def analyze_email(email: EmailMessage):
    analysis = EmailAnalysis()

    analysis.recommended_agent = "email_agent"
    analysis.recommended_action = "review"

    combined_text = (
        f"{email.subject} "
        f"{email.sender} "
        f"{email.snippet}"
    ).lower()

    if any(word in combined_text for word in ["invoice", "receipt", "payment", "billing"]):
        analysis.category = "billing"
        analysis.priority = 7
        analysis.risk_level = 3
        analysis.confidence = 0.75
        analysis.reasoning = "Detected billing or payment-related keywords."
        analysis.supporting_evidence.append("Matched keyword: invoice")
        analysis.recommended_agent = "finance_agent"
        analysis.recommended_action = "review_invoice"
        analysis.suggested_tasks.append("Send invoice to Master Agent for review")

    elif any(word in combined_text for word in ["quote", "estimate", "project", "render", "design", "drone", "photos"]):
        analysis.category = "lead"
        analysis.priority = 8
        analysis.risk_level = 2
        analysis.confidence = 0.8
        analysis.reasoning = "Detected project or service request keywords."
        analysis.supporting_evidence.append("Matched project-related keyword")
        analysis.suggested_tasks.append("Send lead opportunity to Master Agent")

    elif any(word in combined_text for word in ["unsubscribe", "promotion", "sale", "newsletter"]):
        analysis.category = "marketing"
        analysis.priority = 2
        analysis.risk_level = 1
        analysis.confidence = 0.7
        analysis.reasoning = "Detected marketing or newsletter keywords."
        analysis.supporting_evidence.append("Matched marketing-related keyword")

    elif any(word in combined_text for word in ["urgent", "asap", "important"]):
        analysis.category = "priority"
        analysis.priority = 10
        analysis.risk_level = 4
        analysis.confidence = 0.75
        analysis.reasoning = "Detected urgency keywords."
        analysis.supporting_evidence.append("Matched urgency keyword")
        analysis.suggested_tasks.append("Escalate urgent email to Master Agent")

    else:
        analysis.category = "unknown"
        analysis.priority = 5
        analysis.risk_level = 1
        analysis.confidence = 0.3
        analysis.reasoning = "No strong keyword match found."
        analysis.supporting_evidence.append("No keyword rules matched")

    return analysis

if __name__ == "__main__":
    test_email = EmailMessage(
        gmail_id="test_001",
        sender="customer@example.com",
        subject="Need a quote for drone photos",
        snippet="We have a project coming up and need pricing."
    )

    analysis = analyze_email(test_email)

    print("Category:", analysis.category)
    print("Priority:", analysis.priority)
    print("Confidence:", analysis.confidence)
    print("Reasoning:", analysis.reasoning)