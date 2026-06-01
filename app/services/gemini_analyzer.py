import json

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.config import Settings
from app.models import EmailAnalysis, EmailAnalysisRequest


SYSTEM_INSTRUCTION = """
You are Genesis Watch AI, an operational risk assistant for a fund-services email
monitoring workflow. Analyze the supplied email and return only structured JSON
matching the requested schema.

Focus on:
- communication category: redemption request, transaction-related, payment
  instruction, compliance/regulatory, legal, general operational, or other
- urgency based on language, sender significance, deadlines, and risk indicators
- fraud/suspicious activity such as spoofing, irregular payment instructions,
  unusual sender domains, pressure language, changed bank details, or anomalies
- escalation workflow with acknowledgement/reminder/supervisor timing

Human validation is mandatory. Do not recommend automated business execution.
Be concise, auditable, and explicit about reasoning.
""".strip()


class GeminiEmailAnalyzer:
    def __init__(self, settings: Settings) -> None:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is required")
        self.model = settings.gemini_model
        self.client = genai.Client(api_key=settings.gemini_api_key)

    async def analyze(self, email: EmailAnalysisRequest) -> EmailAnalysis:
        prompt = self._build_prompt(email)
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=EmailAnalysis,
                temperature=0.1,
            ),
        )

        if isinstance(response.parsed, EmailAnalysis):
            return response.parsed

        if response.text:
            try:
                return EmailAnalysis.model_validate_json(response.text)
            except ValidationError:
                return EmailAnalysis.model_validate(json.loads(response.text))

        raise RuntimeError("Gemini returned an empty analysis response")

    def _build_prompt(self, email: EmailAnalysisRequest) -> str:
        payload = email.model_dump(mode="json")
        return (
            "Analyze this inbound email for Genesis Watch AI. "
            "Return a JSON object that exactly matches the EmailAnalysis schema.\n\n"
            f"{json.dumps(payload, indent=2)}"
        )
