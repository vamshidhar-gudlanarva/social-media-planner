"""
One-off check: confirms the AgentCore Gateway can issue a token via Cognito
and lists the tools registered on it (used to find the real tool name for
AGENTCORE_TOOL_NAME in .env, which may be prefixed with the target name).

Usage (from the social_media_planner/ directory):
  python scripts/test_list_gateway_tools.py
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


def fetch_access_token(client_id, client_secret, token_url):
    response = requests.post(
        token_url,
        data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response.raise_for_status()
    return response.json()["access_token"]


def list_tools(gateway_url, access_token):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"}
    payload = {"jsonrpc": "2.0", "id": "list-tools-request", "method": "tools/list"}
    response = requests.post(gateway_url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    access_token = fetch_access_token(CLIENT_ID, CLIENT_SECRET, TOKEN_URL)
    tools = list_tools(GATEWAY_URL, access_token)
    print(json.dumps(tools, indent=2))
