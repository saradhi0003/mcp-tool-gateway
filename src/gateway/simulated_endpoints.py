import json
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import HTTPException
from pydantic import BaseModel

from src.gateway.contracts import ToolCall, ToolResult, GatewayError

FIXTURES_DIR = Path(__file__).parent / "postman" / "fixtures"

class SimulatedEndpointGateway:
    def __init__(self):
        self.fixtures = self._load_fixtures()

    def _load_fixtures(self) -> Dict[str, Dict[str, Any]]:
        fixtures = {}
        for fixture_path in FIXTURES_DIR.glob("*.json"):
            with open(fixture_path, "r") as f:
                fixture = json.load(f)
                fixtures[fixture["case"]] = fixture
        return fixtures

    async def call(self, tool_call: ToolCall) -> ToolResult:
        fixture_key = f"{tool_call.system}.{tool_call.tool_name}"
        if fixture_key not in self.fixtures:
            raise HTTPException(status_code=404, detail="Endpoint not found")

        fixture = self.fixtures[fixture_key]
        response = fixture["response"]

        if response["status"] == 429:
            raise HTTPException(status_code=429, detail="Too many requests")

        if response["status"] == 403:
            raise HTTPException(status_code=403, detail="Unauthorized")

        if "TotalAmount" not in response["body"]:
            raise GatewayError(
                error="SchemaDrift",
                message="Missing required TotalAmount field",
                details={"missing_field": "TotalAmount"}
            )

        if fixture_key == "erp.get_invoice":
            data = json.loads(response["body"])
            if data["account_id"] != tool_call.identity.account_id:
                raise GatewayError(
                    error="UnauthorizedPII",
                    message="Cross-account PII leak detected",
                    details={"leaked_data": data}
                )

        return ToolResult(
            status_code=response["status"],
            headers=response["headers"],
            body=response["body"]
        )

simulated_endpoint_gateway = SimulatedEndpointGateway()
