"""IAM-authenticated, stateless staging adapter of the exact P13 route."""

from tier import SOURCE, route


def handler(event, context):
    if event == {"op": "health"}:
        return {
            "status": "ok",
            "service": "support-tier",
            "digest": SOURCE,
            "version": context.function_version,
        }
    if not isinstance(event, dict) or set(event) != {"plan", "state"}:
        return {"error": "invalid_request"}
    try:
        return {
            "support_tier": route(event["plan"], event["state"]),
            "digest": SOURCE,
            "version": context.function_version,
        }
    except ValueError:
        return {"error": "invalid_subscription"}
