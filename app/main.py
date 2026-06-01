from fastapi import Depends, FastAPI, HTTPException, status

from app.audit import audit_log
from app.config import Settings, get_settings
from app.models import (
    AuditEvent,
    EmailAnalysisRequest,
    EmailAnalysisResponse,
    HumanValidationRequest,
    HumanValidationResponse,
)
from app.services.gemini_analyzer import GeminiEmailAnalyzer

app = FastAPI(
    title="Genesis Watch AI",
    description="AI-assisted email classification, risk detection, escalation, and audit API.",
    version="0.1.0",
)


def get_analyzer(settings: Settings = Depends(get_settings)) -> GeminiEmailAnalyzer:
    try:
        return GeminiEmailAnalyzer(settings)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@app.get("/health")
async def health(settings: Settings = Depends(get_settings)) -> dict[str, str | bool]:
    return {
        "status": "ok",
        "gemini_configured": bool(settings.gemini_api_key),
        "model": settings.gemini_model,
    }


@app.post("/emails/analyze", response_model=EmailAnalysisResponse)
async def analyze_email(
    email: EmailAnalysisRequest,
    analyzer: GeminiEmailAnalyzer = Depends(get_analyzer),
) -> EmailAnalysisResponse:
    audit_log.record(
        AuditEvent(
            event_type="email_received",
            message_id=email.message_id,
            details={"subject": email.subject, "sender": email.sender.email},
        )
    )

    try:
        analysis = await analyzer.analyze(email)
    except Exception as exc:
        audit_log.record(
            AuditEvent(
                event_type="analysis_failed",
                message_id=email.message_id,
                details={"error": str(exc)},
            )
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gemini analysis failed: {exc}",
        ) from exc

    response = EmailAnalysisResponse(
        message_id=email.message_id,
        model=analyzer.model,
        analysis=analysis,
    )

    audit_log.record(
        AuditEvent(
            event_type="analysis_completed",
            message_id=email.message_id,
            analysis_id=response.analysis_id,
            details={
                "category": analysis.classification.category,
                "urgency": analysis.urgency.level,
                "risk": analysis.risk.level,
                "fraud_suspicious": analysis.fraud.suspicious,
                "escalation": analysis.escalation.action,
            },
        )
    )
    return response


@app.post("/validations", response_model=HumanValidationResponse)
async def record_validation(validation: HumanValidationRequest) -> HumanValidationResponse:
    response = HumanValidationResponse(
        analysis_id=validation.analysis_id,
        reviewer=validation.reviewer,
        status=validation.status,
    )
    audit_log.record(
        AuditEvent(
            event_type="human_validation_recorded",
            analysis_id=validation.analysis_id,
            actor=validation.reviewer,
            details=validation.model_dump(mode="json"),
        )
    )
    return response


@app.get("/audit/events", response_model=list[AuditEvent])
async def list_audit_events() -> list[AuditEvent]:
    return audit_log.list_events()
