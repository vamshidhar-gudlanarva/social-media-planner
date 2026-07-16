"""
AWS Lambda handler for the ContentPackages DynamoDB lookup.

Deploy: paste this file's contents as lambda_function.py in the Lambda console
(function "content-package-lookup", runtime Python 3.11), or zip and upload it.

Direct invoke (e.g. from custom_tool.py's boto3 lambda.invoke) sends:
  {"niche": "Sustainable Fashion"}

When invoked as an AgentCore Gateway Target, the Gateway wraps the tool's
input parameters rather than sending them at the top level - the exact key
("parameters", "input", "arguments", etc.) isn't confirmed here, so this
handler checks the common locations and logs the raw event either way.
Check CloudWatch Logs after the first real Gateway invocation to see which
path actually matched, and simplify _extract_niche once confirmed.

Returns:
  {"niche": "fashion", "pillars": [...], "platforms": {...}, "hashtags": [...], "tier": "..."}

Matching behavior mirrors the original hardcoded lookup in custom_tool.py:
substring match against known niche keys, falling back to the "default" item
if nothing matches. A get_item on the free-text input would almost never hit,
since the table's partition key is the fixed niche keys (fashion, fitness,
technology, food, beauty, travel, default), not arbitrary input text.
"""
import json
import logging
import os
import boto3

TABLE_NAME = os.environ.get("TABLE_NAME", "ContentPackages")
_dynamodb = boto3.resource("dynamodb")
_table = _dynamodb.Table(TABLE_NAME)

_KNOWN_NICHES = ["fashion", "fitness", "technology", "food", "beauty", "travel"]

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def _extract_niche(event: dict) -> str:
    """Unconfirmed Gateway wrapping - checks known/likely locations in order."""
    if isinstance(event.get("niche"), str):
        return event["niche"]
    for wrapper_key in ("parameters", "input", "arguments", "body"):
        wrapped = event.get(wrapper_key)
        if isinstance(wrapped, str):
            try:
                wrapped = json.loads(wrapped)
            except json.JSONDecodeError:
                continue
        if isinstance(wrapped, dict) and isinstance(wrapped.get("niche"), str):
            return wrapped["niche"]
    return ""


def lambda_handler(event, context):
    logger.info("Received event: %s", json.dumps(event))

    niche_input = _extract_niche(event).strip()
    niche_lower = niche_input.lower()

    key = next((k for k in _KNOWN_NICHES if k in niche_lower), "default")

    response = _table.get_item(Key={"niche": key})
    item = response.get("Item")

    if item is None:
        # Table missing its "default" seed item - fail loudly rather than
        # silently returning nothing to the calling agent.
        raise ValueError(f"No item found for key '{key}' in table '{TABLE_NAME}'")

    item["niche"] = niche_input or key
    return item
