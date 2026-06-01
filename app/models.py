from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CommunicationCategory(str, Enum):
    REDEMPTION_REQUEST = "redemption_request"
    TRANSACTION_RELATED = "transaction_related"
    PAYMENT_INSTRUCTION = "payment_instruction"
    COMPLIANCE_REGULATORY = "compliance_regulatory"
    LEGAL_COMMUNICATION = "legal_communication"
    GENERAL_OPERATIONAL = "general_operational"
    OTHER = "other"


class UrgencyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EscalationAction(str, Enum):
    NONE = "none"
    USER_NOTIFICATION = "user_notification"
    SUPERVISOR_REVIEW = "supervisor_review"
    FRAUD_REVIEW = "fraud_review"
    COMPLIANCE_REVIEW = "compliance_review"
    LEGAL_REVIEW = "legal_review"


class ValidationStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    ADJUSTED = "adjusted"
    REJECTED = "rejected"


class Sender(BaseModel):
    email: EmailStr
    display_name: str | None = None
    domain: str | None = None


class Attachment(BaseModel):
    filename: str
    content_type: str | None = None
    size_bytes: int | None = Field(default=None, ge=0)


class HistoricalContext(BaseModel):
    known_sender: bool | None = None
    usual_sender_domain: str | None = None
    previous_categories: list[CommunicationCategory] = Field(default_factory=list)
    recent_thread_summary: str | None = None
    extra_signals: dict[str, Any] = Field(default_factory=dict)


class EmailAnalysisRequest(BaseModel):
    message_id: str
    sender: Sender
    recipients: list[EmailStr]
    cc: list[EmailStr] = Field(default_factory=list)
    subject: str
    body: str
    received_at: datetime
    attachments: list[Attachment] = Field(default_factory=list)
    thread_id: str | None = None
    historical_context: HistoricalContext | None = None

    @field_validator("subject", "body")
    @classmethod
    def require_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value


class ClassificationResult(BaseModel):
    category: CommunicationCategory
    confidence: float = Field(ge=0, le=1)
    rationale: str


class UrgencyAssessment(BaseModel):
    level: UrgencyLevel
    score: float = Field(ge=0, le=1)
    rationale: str
    response_time_minutes: int | None = Field(default=None, ge=0)


class RiskAssessment(BaseModel):
    level: RiskLevel
    score: float = Field(ge=0, le=1)
    indicators: list[str] = Field(default_factory=list)
    rationale: str


class FraudAssessment(BaseModel):
    suspicious: bool
    score: float = Field(ge=0, le=1)
    indicators: list[str] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)
    rationale: str


class EscalationRecommendation(BaseModel):
    should_escalate: bool
    action: EscalationAction
    notify_roles: list[str] = Field(default_factory=list)
    acknowledgement_required: bool = True
    reminder_after_minutes: int | None = Field(default=None, ge=0)
    supervisor_after_minutes: int | None = Field(default=None, ge=0)
    rationale: str


class EmailAnalysis(BaseModel):
    classification: ClassificationResult
    urgency: UrgencyAssessment
    risk: RiskAssessment
    fraud: FraudAssessment
    escalation: EscalationRecommendation
    summary: str
    next_steps: list[str] = Field(default_factory=list)
    validation_status: ValidationStatus = ValidationStatus.PENDING


class EmailAnalysisResponse(BaseModel):
    analysis_id: UUID = Field(default_factory=uuid4)
    message_id: str
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    model: str
    analysis: EmailAnalysis


class HumanValidationRequest(BaseModel):
    analysis_id: UUID
    reviewer: EmailStr
    status: ValidationStatus
    corrected_category: CommunicationCategory | None = None
    corrected_urgency: UrgencyLevel | None = None
    corrected_risk: RiskLevel | None = None
    notes: str | None = None


class HumanValidationResponse(BaseModel):
    validation_id: UUID = Field(default_factory=uuid4)
    analysis_id: UUID
    reviewer: EmailStr
    status: ValidationStatus
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AuditEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    message_id: str | None = None
    analysis_id: UUID | None = None
    actor: str = "system"
    details: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(use_enum_values=True)
