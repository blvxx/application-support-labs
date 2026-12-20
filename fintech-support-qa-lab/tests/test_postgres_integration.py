import hashlib
import hmac
import json
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import Base, LedgerEntry, WEBHOOK_SECRET, app, get_db
from scripts.support_diagnostics import inspect_database_read_only

DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="Set TEST_DATABASE_URL to run PostgreSQL integration checks",
)


def test_payment_api_and_signed_webhook_use_postgres():
    engine = create_engine(DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    reference = f"PG-{uuid.uuid4().hex[:12]}"
    try:
        with TestClient(app) as client:
            readiness = client.get("/health/ready")
            assert readiness.status_code == 200
            assert readiness.json()["database"] == "ok"

            created = client.post(
                "/payments",
                json={
                    "customer_reference": reference,
                    "amount_minor": 12500,
                    "currency": "RUB",
                },
            )
            assert created.status_code == 201
            payment_id = created.json()["id"]
            assert created.json()["status"] == "pending"

            fetched = client.get(f"/payments/{payment_id}")
            assert fetched.status_code == 200
            assert fetched.json()["customer_reference"] == reference

            payload = {
                "event_id": f"evt-{uuid.uuid4().hex}",
                "payment_id": payment_id,
                "status": "paid",
            }
            body = json.dumps(payload, separators=(",", ":")).encode()
            signature = hmac.new(
                WEBHOOK_SECRET.encode(), body, hashlib.sha256
            ).hexdigest()
            webhook_headers = {
                "Content-Type": "application/json",
                "X-Signature": f"sha256={signature}",
            }
            webhook = client.post(
                "/webhooks/payment-status",
                content=body,
                headers=webhook_headers,
            )
            assert webhook.status_code == 200
            assert webhook.json()["duplicate"] is False

            retry = client.post(
                "/webhooks/payment-status",
                content=body,
                headers=webhook_headers,
            )
            assert retry.status_code == 200
            assert retry.json()["duplicate"] is True

            updated = client.get(f"/payments/{payment_id}")
            assert updated.status_code == 200
            assert updated.json()["status"] == "paid"

            reconciliation = client.get("/ops/reconciliation")
            assert reconciliation.status_code == 200
            assert reconciliation.json()["status"] == "ok"

            with TestingSessionLocal() as db:
                ledger_entries = (
                    db.query(LedgerEntry)
                    .filter_by(payment_id=payment_id)
                    .all()
                )
            assert len(ledger_entries) == 2
            assert {entry.amount_minor for entry in ledger_entries} == {12500}
            assert {entry.currency for entry in ledger_entries} == {"RUB"}
            assert {entry.source_event_id for entry in ledger_entries} == {
                payload["event_id"]
            }

            diagnostics = inspect_database_read_only(DATABASE_URL)
            assert diagnostics["status"] == "available"
            assert diagnostics["engine"] == "postgresql"
            assert diagnostics["table_counts"]["payments"] >= 1
            assert diagnostics["table_counts"]["ledger_entries"] >= 2
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
