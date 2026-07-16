import json
import os
import time
from crewai.tools import BaseTool
from typing import Type
from pydantic import BaseModel, Field
import requests


class ContentPackageInput(BaseModel):
    """Input schema for ContentPackageTool."""
    niche: str = Field(..., description="The content niche or topic to look up, e.g. 'Sustainable Fashion' or 'Fitness'.")


# Cognito client-credentials + AgentCore Gateway (MCP) config. All environment-
# specific - no hardcoded fallbacks, so a missing var fails loudly instead of
# silently pointing at this dev Gateway. Supplied at deploy time via the
# AgentCore Runtime's environment configuration, same as the other secrets -
# never baked into the image.
_TOKEN_URL = os.environ.get("COGNITO_TOKEN_URL")
_CLIENT_ID = os.environ.get("COGNITO_CLIENT_ID")
_CLIENT_SECRET = os.environ.get("COGNITO_CLIENT_SECRET")
_GATEWAY_URL = os.environ.get("AGENTCORE_GATEWAY_URL")
# Namespaced with its target name - confirmed via tools/list (Gateway prefixes
# the tool name with the target it's registered under).
_TOOL_NAME = os.environ.get("AGENTCORE_TOOL_NAME")

_token_cache = {"access_token": None, "expires_at": 0}


def _fetch_access_token() -> str:
    if _token_cache["access_token"] and time.time() < _token_cache["expires_at"]:
        return _token_cache["access_token"]

    response = requests.post(
        _TOKEN_URL,
        data={"grant_type": "client_credentials", "client_id": _CLIENT_ID, "client_secret": _CLIENT_SECRET},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response.raise_for_status()
    token_data = response.json()

    _token_cache["access_token"] = token_data["access_token"]
    # Refresh a bit early rather than exactly at expiry.
    _token_cache["expires_at"] = time.time() + token_data.get("expires_in", 3600) - 60
    return _token_cache["access_token"]


def _call_gateway_tool(tool_name: str, arguments: dict) -> dict:
    access_token = _fetch_access_token()
    payload = {
        "jsonrpc": "2.0",
        "id": "content-package-lookup-request",
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    response = requests.post(
        _GATEWAY_URL,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"},
        json=payload,
    )
    response.raise_for_status()
    result = response.json()

    if "error" in result:
        raise RuntimeError(f"Gateway tool call failed: {result['error']}")

    # MCP tool results come back under result.content as a list of parts;
    # a text part holding JSON is the expected shape for this Lambda target.
    content = result["result"]["content"]
    text_part = next(part["text"] for part in content if part.get("type") == "text")
    return json.loads(text_part)


class ContentPackageTool(BaseTool):
    name: str = "Content Package Catalog Lookup"
    description: str = (
        "Looks up the agency's internal content package for a given niche/topic: "
        "content pillars, platform posting cadence, an approved hashtag set, and the "
        "pricing tier. Use this alongside live web research to ground recommendations "
        "in what the agency actually offers and has pre-approved, since this data isn't "
        "available from a web search."
    )
    args_schema: Type[BaseModel] = ContentPackageInput

    def _run(self, niche: str) -> str:
        package = _call_gateway_tool(_TOOL_NAME, {"niche": niche})

        platforms = "\n".join(f"  - {platform}: {cadence}" for platform, cadence in package["platforms"].items())
        pillars = "\n".join(f"  - {pillar}" for pillar in package["pillars"])
        return (
            f"Content Package - {niche}\n"
            f"Content pillars:\n{pillars}\n"
            f"Platform cadence:\n{platforms}\n"
            f"Approved hashtags: {', '.join(package['hashtags'])}\n"
            f"Package tier: {package['tier']}"
        )
