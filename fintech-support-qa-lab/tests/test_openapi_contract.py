from app.main import app


def test_required_api_routes_and_methods_are_documented():
    schema = app.openapi()
    paths = schema["paths"]

    expected = {
        "/health": {"get"},
        "/health/ready": {"get"},
        "/payments": {"post"},
        "/payments/{payment_id}": {"get"},
        "/payments/{payment_id}/status": {"patch"},
        "/webhooks/payment-status": {"post"},
        "/ops/reconciliation": {"get"},
    }
    for path, methods in expected.items():
        assert path in paths
        assert methods <= set(paths[path])

    operation_ids = [
        operation["operationId"]
        for path_item in paths.values()
        for method, operation in path_item.items()
        if method in {"get", "post", "put", "patch", "delete"}
    ]
    assert len(operation_ids) == len(set(operation_ids))


def test_payment_create_contract_keeps_strict_minor_unit_and_currency_fields():
    schema = app.openapi()
    payment = schema["components"]["schemas"]["PaymentCreate"]

    assert set(payment["required"]) == {"customer_reference", "amount_minor"}
    properties = payment["properties"]
    assert properties["customer_reference"]["type"] == "string"
    assert properties["customer_reference"]["minLength"] == 3
    assert properties["customer_reference"]["maxLength"] == 64
    assert properties["amount_minor"]["type"] == "integer"
    assert properties["amount_minor"]["exclusiveMinimum"] == 0
    assert properties["amount_minor"]["maximum"] == 100_000_000
    assert properties["currency"]["pattern"] == "^[A-Z]{3}$"


def test_webhook_contract_exposes_signature_header_and_documented_rejections():
    schema = app.openapi()
    operation = schema["paths"]["/webhooks/payment-status"]["post"]
    parameters = operation.get("parameters", [])
    signature = next(
        parameter
        for parameter in parameters
        if parameter["name"] == "X-Signature"
    )

    assert signature["in"] == "header"
    assert operation["requestBody"]["required"] is True
    assert {"200", "401", "404", "409", "422"} <= set(operation["responses"])

    transition = schema["paths"]["/payments/{payment_id}/status"]["patch"]
    assert {"200", "404", "409", "422"} <= set(transition["responses"])
    readiness = schema["paths"]["/health/ready"]["get"]
    assert {"200", "503"} <= set(readiness["responses"])
