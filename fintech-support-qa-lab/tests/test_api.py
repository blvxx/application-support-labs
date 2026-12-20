import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, LedgerEntry, Payment, WEBHOOK_SECRET, app, get_db

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=TEST_ENGINE)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield


def create_payment(reference="ORDER-1001"):
    response = client.post(
        "/payments",
        json={"customer_reference": reference, "amount_minor": 159900, "currency": "RUB"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def signed_headers(payload):
    body = json.dumps(payload, separators=(",", ":")).encode()
    signature = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return body, {"Content-Type": "application/json", "X-Signature": f"sha256={signature}"}


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_readiness_check():
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


def test_database_readiness_returns_503_when_database_is_unavailable():
    from sqlalchemy.exc import OperationalError

    class UnavailableSession:
        def execute(self, statement):
            raise OperationalError("SELECT 1", {}, Exception("database offline"))

        def close(self):
            pass

    def unavailable_db():
        yield UnavailableSession()

    app.dependency_overrides[get_db] = unavailable_db
    try:
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert response.json()["detail"] == "Database unavailable"
    finally:
        app.dependency_overrides[get_db] = override_get_db


def test_create_and_get_payment():
    payment_id = create_payment()
    fetched = client.get(f"/payments/{payment_id}")
    assert fetched.status_code == 200
    assert fetched.json()["customer_reference"] == "ORDER-1001"


def test_reject_invalid_amount():
    response = client.post(
        "/payments",
        json={"customer_reference": "ORDER-1002", "amount_minor": 0, "currency": "RUB"},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("amount", [True, 1.5, "159900"])
def test_reject_non_integer_amount(amount):
    response = client.post(
        "/payments",
        json={
            "customer_reference": "ORDER-1002",
            "amount_minor": amount,
            "currency": "RUB",
        },
    )
    assert response.status_code == 422


def test_customer_reference_is_trimmed_and_blank_value_is_rejected():
    created = client.post(
        "/payments",
        json={
            "customer_reference": "  ORDER-TRIM  ",
            "amount_minor": 159900,
            "currency": "RUB",
        },
    )
    assert created.status_code == 201
    assert created.json()["customer_reference"] == "ORDER-TRIM"

    blank = client.post(
        "/payments",
        json={"customer_reference": "   ", "amount_minor": 159900, "currency": "RUB"},
    )
    assert blank.status_code == 422


def test_unknown_payment_returns_404():
    response = client.get("/payments/99999")
    assert response.status_code == 404


def test_valid_status_transition():
    payment_id = create_payment("ORDER-1003")
    updated = client.patch(f"/payments/{payment_id}/status", json={"status": "paid"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "paid"

    with TestingSessionLocal() as db:
        entries = (
            db.query(LedgerEntry)
            .filter_by(payment_id=payment_id)
            .order_by(LedgerEntry.account_code)
            .all()
        )
    assert len(entries) == 2
    assert {(entry.account_code, entry.side) for entry in entries} == {
        ("processor_clearing", "debit"),
        ("merchant_payable", "credit"),
    }
    assert {entry.amount_minor for entry in entries} == {159900}
    assert {entry.currency for entry in entries} == {"RUB"}
    assert client.get("/ops/reconciliation").json()["status"] == "ok"


def test_failed_payment_does_not_create_ledger_entries():
    payment_id = create_payment("ORDER-FAILED-LEDGER")
    updated = client.patch(f"/payments/{payment_id}/status", json={"status": "failed"})

    assert updated.status_code == 200
    with TestingSessionLocal() as db:
        entries = db.query(LedgerEntry).filter_by(payment_id=payment_id).all()
    assert entries == []
    assert client.get("/ops/reconciliation").json()["status"] == "ok"


def test_reconciliation_flags_possible_duplicate_paid_payments():
    first_id = create_payment("ORDER-DUPLICATE-CANDIDATE")
    second_id = create_payment("ORDER-DUPLICATE-CANDIDATE")
    for payment_id in (first_id, second_id):
        response = client.patch(
            f"/payments/{payment_id}/status",
            json={"status": "paid"},
        )
        assert response.status_code == 200

    report = client.get("/ops/reconciliation").json()

    finding = next(
        item for item in report["findings"]
        if item["code"] == "possible_duplicate_paid_payments"
    )
    assert finding["customer_reference"] == "ORDER-DUPLICATE-CANDIDATE"
    assert finding["payment_ids"] == [first_id, second_id]
    assert finding["amount_minor"] == 159900
    assert finding["currency"] == "RUB"


def test_reconciliation_flags_stale_pending_payment_as_candidate():
    payment_id = create_payment("ORDER-MISSING-WEBHOOK")
    with TestingSessionLocal() as db:
        payment = db.get(Payment, payment_id)
        payment.created_at = datetime.now(timezone.utc) - timedelta(minutes=45)
        db.commit()

    report = client.get("/ops/reconciliation").json()

    finding = next(
        item for item in report["findings"]
        if item["code"] == "stale_pending_payment"
    )
    assert finding["payment_id"] == payment_id
    assert finding["age_minutes"] >= 45
    assert finding["threshold_minutes"] == 15
    assert client.get(f"/payments/{payment_id}").json()["status"] == "pending"


def test_reconciliation_is_read_only():
    payment_id = create_payment("ORDER-READONLY")
    client.patch(f"/payments/{payment_id}/status", json={"status": "paid"})
    with TestingSessionLocal() as db:
        before = [
            (entry.account_code, entry.side, entry.amount_minor)
            for entry in db.query(LedgerEntry)
            .filter_by(payment_id=payment_id)
            .order_by(LedgerEntry.id)
            .all()
        ]

    first_report = client.get("/ops/reconciliation").json()
    second_report = client.get("/ops/reconciliation").json()

    with TestingSessionLocal() as db:
        after = [
            (entry.account_code, entry.side, entry.amount_minor)
            for entry in db.query(LedgerEntry)
            .filter_by(payment_id=payment_id)
            .order_by(LedgerEntry.id)
            .all()
        ]
    assert first_report == second_report
    assert before == after


def test_reconciliation_flags_possible_duplicate_paid_payments():
    first_id = create_payment("ORDER-DUPLICATE-CANDIDATE")
    second_id = create_payment("ORDER-DUPLICATE-CANDIDATE")
    for payment_id in (first_id, second_id):
        response = client.patch(
            f"/payments/{payment_id}/status",
            json={"status": "paid"},
        )
        assert response.status_code == 200

    report = client.get("/ops/reconciliation").json()

    finding = next(
        item for item in report["findings"]
        if item["code"] == "possible_duplicate_paid_payments"
    )
    assert finding["customer_reference"] == "ORDER-DUPLICATE-CANDIDATE"
    assert finding["payment_ids"] == [first_id, second_id]
    assert finding["amount_minor"] == 159900
    assert finding["currency"] == "RUB"


def test_reconciliation_flags_stale_pending_payment_as_candidate():
    payment_id = create_payment("ORDER-MISSING-WEBHOOK")
    with TestingSessionLocal() as db:
        payment = db.get(Payment, payment_id)
        payment.created_at = datetime.now(timezone.utc) - timedelta(minutes=45)
        db.commit()

    report = client.get("/ops/reconciliation").json()

    finding = next(
        item for item in report["findings"]
        if item["code"] == "stale_pending_payment"
    )
    assert finding["payment_id"] == payment_id
    assert finding["age_minutes"] >= 45
    assert finding["threshold_minutes"] == 15
    assert client.get(f"/payments/{payment_id}").json()["status"] == "pending"


def test_reconciliation_is_read_only():
    payment_id = create_payment("ORDER-READONLY")
    client.patch(f"/payments/{payment_id}/status", json={"status": "paid"})
    with TestingSessionLocal() as db:
        before = [
            (entry.account_code, entry.side, entry.amount_minor)
            for entry in db.query(LedgerEntry)
            .filter_by(payment_id=payment_id)
            .order_by(LedgerEntry.id)
            .all()
        ]

    first_report = client.get("/ops/reconciliation").json()
    second_report = client.get("/ops/reconciliation").json()

    with TestingSessionLocal() as db:
        after = [
            (entry.account_code, entry.side, entry.amount_minor)
            for entry in db.query(LedgerEntry)
            .filter_by(payment_id=payment_id)
            .order_by(LedgerEntry.id)
            .all()
        ]
    assert first_report == second_report
    assert before == after


def test_reconciliation_detects_paid_payment_without_ledger():
    payment_id = create_payment("ORDER-MISSING-LEDGER")
    with TestingSessionLocal() as db:
        payment = db.get(Payment, payment_id)
        payment.status = "paid"
        db.commit()

    report = client.get("/ops/reconciliation")
    assert report.status_code == 200
    assert report.json()["status"] == "issues_found"
    assert {
        "code": "paid_payment_missing_ledger",
        "payment_id": payment_id,
    } in report.json()["findings"]


def test_reconciliation_detects_unbalanced_ledger():
    payment_id = create_payment("ORDER-UNBALANCED-LEDGER")
    updated = client.patch(f"/payments/{payment_id}/status", json={"status": "paid"})
    assert updated.status_code == 200

    with TestingSessionLocal() as db:
        debit = db.query(LedgerEntry).filter_by(
            payment_id=payment_id, side="debit"
        ).one()
        debit.amount_minor += 1
        db.commit()

    findings = client.get("/ops/reconciliation").json()["findings"]
    assert {
        "code": "unbalanced_ledger_journal",
        "payment_id": payment_id,
    } in findings
    assert {
        "code": "ledger_payment_amount_mismatch",
        "payment_id": payment_id,
    } in findings


def test_terminal_status_cannot_be_changed():
    payment_id = create_payment("ORDER-1004")
    client.patch(f"/payments/{payment_id}/status", json={"status": "paid"})
    response = client.patch(f"/payments/{payment_id}/status", json={"status": "failed"})
    assert response.status_code == 409


def test_webhook_updates_payment_with_valid_signature():
    payment_id = create_payment("ORDER-WH-1")
    payload = {"event_id": "evt-1001", "payment_id": payment_id, "status": "paid"}
    body, headers = signed_headers(payload)
    response = client.post("/webhooks/payment-status", content=body, headers=headers)
    assert response.status_code == 200
    assert response.json()["duplicate"] is False
    assert client.get(f"/payments/{payment_id}").json()["status"] == "paid"

    with TestingSessionLocal() as db:
        entries = db.query(LedgerEntry).filter_by(payment_id=payment_id).all()
    assert len(entries) == 2
    assert {entry.source_event_id for entry in entries} == {"evt-1001"}
    assert client.get("/ops/reconciliation").json()["status"] == "ok"


def test_webhook_rejects_invalid_signature():
    payment_id = create_payment("ORDER-WH-2")
    payload = {"event_id": "evt-1002", "payment_id": payment_id, "status": "paid"}
    body = json.dumps(payload).encode()
    response = client.post(
        "/webhooks/payment-status",
        content=body,
        headers={"X-Signature": "sha256=invalid"},
    )
    assert response.status_code == 401
    assert client.get(f"/payments/{payment_id}").json()["status"] == "pending"


def test_webhook_is_idempotent_for_same_event_and_payload():
    payment_id = create_payment("ORDER-WH-3")
    payload = {"event_id": "evt-1003", "payment_id": payment_id, "status": "paid"}
    body, headers = signed_headers(payload)
    first = client.post("/webhooks/payment-status", content=body, headers=headers)
    second = client.post("/webhooks/payment-status", content=body, headers=headers)

    reordered_payload = {
        "status": "paid",
        "payment_id": payment_id,
        "event_id": "evt-1003",
    }
    reordered_body = json.dumps(reordered_payload, indent=2).encode()
    reordered_signature = hmac.new(
        WEBHOOK_SECRET.encode(), reordered_body, hashlib.sha256
    ).hexdigest()
    reordered_headers = {
        "Content-Type": "application/json",
        "X-Signature": f"sha256={reordered_signature}",
    }
    third = client.post(
        "/webhooks/payment-status",
        content=reordered_body,
        headers=reordered_headers,
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    with TestingSessionLocal() as db:
        entries = db.query(LedgerEntry).filter_by(payment_id=payment_id).all()
    assert len(entries) == 2
    assert third.status_code == 200
    assert third.json()["duplicate"] is True


def test_webhook_rejects_blank_event_id():
    payment_id = create_payment("ORDER-WH-BLANK")
    payload = {"event_id": "   ", "payment_id": payment_id, "status": "paid"}
    body, headers = signed_headers(payload)

    response = client.post("/webhooks/payment-status", content=body, headers=headers)

    assert response.status_code == 422
    assert client.get(f"/payments/{payment_id}").json()["status"] == "pending"


def test_webhook_returns_404_for_unknown_payment():
    payload = {"event_id": "evt-unknown-payment", "payment_id": 999999, "status": "paid"}
    body, headers = signed_headers(payload)

    response = client.post("/webhooks/payment-status", content=body, headers=headers)

    assert response.status_code == 404


def test_webhook_rejects_reused_event_id_with_different_payload():
    payment_id = create_payment("ORDER-WH-4")
    first_payload = {"event_id": "evt-1004", "payment_id": payment_id, "status": "paid"}
    first_body, first_headers = signed_headers(first_payload)
    assert client.post("/webhooks/payment-status", content=first_body, headers=first_headers).status_code == 200

    second_payload = {"event_id": "evt-1004", "payment_id": payment_id, "status": "failed"}
    second_body, second_headers = signed_headers(second_payload)
    response = client.post("/webhooks/payment-status", content=second_body, headers=second_headers)
    assert response.status_code == 409
