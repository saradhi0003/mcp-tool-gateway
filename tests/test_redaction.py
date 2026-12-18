from gateway.redaction import redact_data

def test_pii_redaction():
    data = {
        "user": "John Doe",
        "email": "john.doe@example.com",
        "phone": "555-0199",
        "nested": {
            "ssn": "123-45-6789",
            "safe": "data"
        }
    }
    redacted = redact_data(data)
    
    assert redacted["email"] == "<EMAIL>"
    assert redacted["phone"] == "<PHONE>"
    assert redacted["nested"]["ssn"] == "<SSN>"
    assert redacted["nested"]["safe"] == "data"
    assert redacted["user"] == "John Doe"
