import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from enum import Enum
from typing import Generator
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    text,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fintech_lab.db")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "local-demo-secret-change-me")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class PaymentStatus(str, Enum):
    pending = "pending"
    paid = "paid"
    failed = "failed"


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    customer_reference: Mapped[str] = mapped_column(String(64), index=True)
    amount_minor: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="RUB")
    status: Mapped[str] = mapped_column(String(16), default=PaymentStatus.pending.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    payload_hash: Mapped[str] = mapped_column(String(64))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class LedgerEntry(Base):
    """One line in the demo's double-entry payment settlement journal."""

    __tablename__ = "ledger_entries"
    __table_args__ = (
        UniqueConstraint("payment_id", "account_code", name="uq_ledger_payment_account"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    journal_id: Mapped[str] = mapped_column(String(36), index=True)
    payment_id: Mapped[int] = mapped_column(
        ForeignKey("payments.id", ondelete="RESTRICT"), index=True
    )
    account_code: Mapped[str] = mapped_column(String(64))
    side: Mapped[str] = mapped_column(String(6))
    amount_minor: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3))
    source_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(bind=engine)


class PaymentCreate(BaseModel):
    customer_reference: str = Field(min_length=3, max_length=64)
    amount_minor: int = Field(strict=True, gt=0, le=100_000_000)
    currency: str = Field(default="RUB", pattern="^[A-Z]{3}$")

    @field_validator("customer_reference", mode="before")
    @classmethod
    def normalize_customer_reference(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class PaymentStatusUpdate(BaseModel):
    status: PaymentStatus


class WebhookPaymentEvent(BaseModel):
    event_id: str = Field(min_length=3, max_length=128)
    payment_id: int = Field(strict=True, gt=0)
    status: PaymentStatus

    @field_validator("event_id", mode="before")
    @classmethod
    def normalize_event_id(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_reference: str
    amount_minor: int
    currency: str
    status: PaymentStatus
    created_at: datetime


app = FastAPI(title="Fintech Support & QA Lab API", version="0.2.0")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def allowed_status_transition(current: str, target: str) -> bool:
    allowed = {
        PaymentStatus.pending.value: {PaymentStatus.paid.value, PaymentStatus.failed.value},
        PaymentStatus.paid.value: set(),
        PaymentStatus.failed.value: set(),
    }
    return target in allowed.get(current, set())


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    expected = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    supplied = signature.strip()
    if supplied.startswith("sha256="):
        supplied = supplied.removeprefix("sha256=")
    if len(supplied) != 64 or any(
        character not in "0123456789abcdefABCDEF" for character in supplied
    ):
        return False
    return hmac.compare_digest(expected, supplied.lower())


def post_payment_ledger(
    db: Session,
    payment: Payment,
    source_event_id: str | None = None,
) -> None:
    """Stage a balanced two-line journal in the caller's transaction."""
    existing = db.query(LedgerEntry).filter_by(payment_id=payment.id).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Ledger journal already exists")

    journal_id = str(uuid4())
    db.add_all(
        [
            LedgerEntry(
                journal_id=journal_id,
                payment_id=payment.id,
                account_code="processor_clearing",
                side="debit",
                amount_minor=payment.amount_minor,
                currency=payment.currency,
                source_event_id=source_event_id,
            ),
            LedgerEntry(
                journal_id=journal_id,
                payment_id=payment.id,
                account_code="merchant_payable",
                side="credit",
                amount_minor=payment.amount_minor,
                currency=payment.currency,
                source_event_id=source_event_id,
            ),
        ]
    )


STALE_PENDING_MINUTES = 15


def _as_utc(value: datetime) -> datetime:
    """Normalize database timestamps (including SQLite's naive values) to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def build_reconciliation_report(db: Session) -> dict[str, object]:
    """Compare payment states with ledger journals without modifying data."""
    payments = db.query(Payment).order_by(Payment.id).all()
    entries = db.query(LedgerEntry).order_by(LedgerEntry.id).all()
    entries_by_payment: dict[int, list[LedgerEntry]] = {}
    for entry in entries:
        entries_by_payment.setdefault(entry.payment_id, []).append(entry)

    findings: list[dict[str, object]] = []
    paid_by_reference: dict[tuple[str, int, str], list[int]] = {}
    now = datetime.now(timezone.utc)

    for payment in payments:
        if payment.status == PaymentStatus.paid.value:
            key = (
                payment.customer_reference,
                payment.amount_minor,
                payment.currency,
            )
            paid_by_reference.setdefault(key, []).append(payment.id)

        if payment.status == PaymentStatus.pending.value:
            age_minutes = int(
                (now - _as_utc(payment.created_at)).total_seconds() // 60
            )
            if age_minutes >= STALE_PENDING_MINUTES:
                findings.append(
                    {
                        "code": "stale_pending_payment",
                        "payment_id": payment.id,
                        "customer_reference": payment.customer_reference,
                        "age_minutes": age_minutes,
                        "threshold_minutes": STALE_PENDING_MINUTES,
                    }
                )
        payment_entries = entries_by_payment.get(payment.id, [])
        if payment.status == PaymentStatus.paid.value and not payment_entries:
            findings.append(
                {"code": "paid_payment_missing_ledger", "payment_id": payment.id}
            )
            continue
        if payment.status != PaymentStatus.paid.value and payment_entries:
            findings.append(
                {
                    "code": "unpaid_payment_has_ledger",
                    "payment_id": payment.id,
                }
            )
            continue
        if not payment_entries:
            continue

        expected_lines = {
            ("processor_clearing", "debit"),
            ("merchant_payable", "credit"),
        }
        actual_lines = {(entry.account_code, entry.side) for entry in payment_entries}
        journal_ids = {entry.journal_id for entry in payment_entries}
        if len(payment_entries) != 2 or actual_lines != expected_lines or len(journal_ids) != 1:
            findings.append(
                {"code": "invalid_ledger_journal_lines", "payment_id": payment.id}
            )

        debit_total = sum(
            entry.amount_minor for entry in payment_entries if entry.side == "debit"
        )
        credit_total = sum(
            entry.amount_minor for entry in payment_entries if entry.side == "credit"
        )
        if debit_total != credit_total:
            findings.append(
                {"code": "unbalanced_ledger_journal", "payment_id": payment.id}
            )

        if any(
            entry.amount_minor != payment.amount_minor
            or entry.currency != payment.currency
            for entry in payment_entries
        ):
            findings.append(
                {"code": "ledger_payment_amount_mismatch", "payment_id": payment.id}
            )

    for (key, payment_ids) in sorted(paid_by_reference.items()):
        if len(payment_ids) > 1:
            customer_reference, amount_minor, currency = key
            findings.append(
                {
                    "code": "possible_duplicate_paid_payments",
                    "customer_reference": customer_reference,
                    "amount_minor": amount_minor,
                    "currency": currency,
                    "payment_ids": sorted(payment_ids),
                    "candidate_count": len(payment_ids),
                }
            )

    return {
        "status": "ok" if not findings else "issues_found",
        "payments_checked": len(payments),
        "journals_checked": len({entry.journal_id for entry in entries}),
        "ledger_entries_checked": len(entries),
        "webhook_events_checked": db.query(WebhookEvent).count(),
        "findings": findings,
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", responses={503: {"description": "Database unavailable"}})
def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
    """Check that the API can reach its configured database."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready", "database": "ok"}


@app.post("/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment(payload: PaymentCreate, db: Session = Depends(get_db)) -> Payment:
    payment = Payment(**payload.model_dump(), status=PaymentStatus.pending.value)
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


@app.get("/payments/{payment_id}", response_model=PaymentOut, responses={404: {"description": "Payment not found"}})
def get_payment(payment_id: int, db: Session = Depends(get_db)) -> Payment:
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@app.patch(
    "/payments/{payment_id}/status",
    response_model=PaymentOut,
    responses={
        404: {"description": "Payment not found"},
        409: {"description": "Invalid terminal status transition"},
    },
)
def update_payment_status(
    payment_id: int,
    payload: PaymentStatusUpdate,
    db: Session = Depends(get_db),
) -> Payment:
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    if not allowed_status_transition(payment.status, payload.status.value):
        raise HTTPException(
            status_code=409,
            detail=f"Invalid payment status transition: {payment.status} -> {payload.status.value}",
        )
    payment.status = payload.status.value
    if payload.status == PaymentStatus.paid:
        post_payment_ledger(db, payment)
    db.commit()
    db.refresh(payment)
    return payment


@app.get("/ops/reconciliation")
def reconcile_payments(db: Session = Depends(get_db)) -> dict[str, object]:
    """Read-only check for payment/ledger consistency."""
    return build_reconciliation_report(db)


@app.post(
    "/webhooks/payment-status",
    responses={
        401: {"description": "Invalid webhook signature"},
        404: {"description": "Payment not found"},
        409: {"description": "Webhook event or payment transition conflict"},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["event_id", "payment_id", "status"],
                        "properties": {
                            "event_id": {"type": "string", "minLength": 3, "maxLength": 128},
                            "payment_id": {"type": "integer", "exclusiveMinimum": 0},
                            "status": {
                                "type": "string",
                                "enum": ["pending", "paid", "failed"],
                            },
                        },
                    },
                    "example": {
                        "event_id": "evt-demo-001",
                        "payment_id": 1,
                        "status": "paid",
                    },
                }
            },
        }
    },
)
async def receive_payment_webhook(
    request: Request,
    x_signature: str = Header(default="", alias="X-Signature"),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    raw_body = await request.body()
    if not x_signature or not verify_webhook_signature(raw_body, x_signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = WebhookPaymentEvent.model_validate_json(raw_body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid webhook payload") from exc

    # Hash the validated payload, not the raw JSON bytes. Whitespace and key order
    # must not turn a legitimate retry into an idempotency conflict.
    canonical_payload = json.dumps(
        payload.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    payload_hash = hashlib.sha256(canonical_payload).hexdigest()
    existing_event = db.query(WebhookEvent).filter_by(event_id=payload.event_id).first()
    if existing_event:
        if existing_event.payload_hash != payload_hash:
            raise HTTPException(status_code=409, detail="Event ID was already used with a different payload")
        return {"status": "accepted", "duplicate": True, "event_id": payload.event_id}

    payment = db.get(Payment, payload.payment_id)
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    if not allowed_status_transition(payment.status, payload.status.value):
        raise HTTPException(
            status_code=409,
            detail=f"Invalid payment status transition: {payment.status} -> {payload.status.value}",
        )

    payment.status = payload.status.value
    if payload.status == PaymentStatus.paid:
        post_payment_ledger(db, payment, source_event_id=payload.event_id)
    db.add(WebhookEvent(event_id=payload.event_id, payload_hash=payload_hash))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # A concurrent delivery may have committed the same event first.
        existing_event = db.query(WebhookEvent).filter_by(event_id=payload.event_id).first()
        if existing_event and existing_event.payload_hash == payload_hash:
            return {"status": "accepted", "duplicate": True, "event_id": payload.event_id}
        raise HTTPException(status_code=409, detail="Webhook event conflict") from exc

    return {"status": "accepted", "duplicate": False, "event_id": payload.event_id}
