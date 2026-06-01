from datetime import datetime, timezone
from unittest import TestCase

from app.models import EmailAnalysisRequest


class EmailAnalysisRequestTests(TestCase):
    def test_accepts_valid_payload(self) -> None:
        request = EmailAnalysisRequest(
            message_id="msg-001",
            sender={"email": "client@example.com"},
            recipients=["ops@example.com"],
            subject="Urgent redemption request",
            body="Please process this redemption today.",
            received_at=datetime.now(timezone.utc),
        )

        self.assertEqual(request.message_id, "msg-001")
        self.assertEqual(request.sender.email, "client@example.com")
