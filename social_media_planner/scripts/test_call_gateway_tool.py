"""
One-off check: calls the registered content_package_lookup tool via the
Gateway's tools/call and prints the FULL raw response, so we can see exactly
how Gateway wraps the Lambda's return value (used to debug custom_tool.py's
_call_gateway_tool parsing).

Usage (from the social_media_planner/ directory):
  python scripts/test_call_gateway_tool.py
"""
import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.environ["COGNITO_CLIENT_ID"]
CLIENT_SECRET = os.environ["COGNITO_CLIENT_SECRET"]
TOKEN_URL = os.environ["COGNITO_TOKEN_URL"]
GATEWAY_URL = os.environ["AGENTCORE_GATEWAY_URL"]
TOOL_NAME = os.environ["AGENTCORE_TOOL_NAME"]


def fetch_access_token(client_id, client_secret, token_url):
    response = requests.post(
        token_url,
        data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response.raise_for_status()
    return response.json()["access_token"]


def call_tool(gateway_url, access_token, tool_name, arguments):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"}
    payload = {
        "jsonrpc": "2.0",
        "id": "call-tool-request",
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    response = requests.post(gateway_url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    access_token = fetch_access_token(CLIENT_ID, CLIENT_SECRET, TOKEN_URL)
    result = call_tool(GATEWAY_URL, access_token, TOOL_NAME, {"niche": "fitness"})
    print(json.dumps(result, indent=2))
