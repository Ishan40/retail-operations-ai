import json
import os
from datetime import datetime, timezone

import boto3
from botocore.exceptions import BotoCoreError, ClientError


dynamodb_resource = boto3.resource("dynamodb")


def log(level, message, **fields):
    print(json.dumps({"level": level, "message": message, **fields}))



SENTIMENT_VALUES = {"positive", "neutral", "negative"}
URGENCY_VALUES = {"low", "medium", "high"}
CATEGORY_VALUES = {
    "billing", "service", "delivery",
    "technical", "compliance", "other",
}


def normalize_detail(event):
    if not isinstance(event, dict):
        raise ValueError("Event must be a dictionary")

    detail = event.get("detail")
    if not isinstance(detail, dict):
        raise ValueError("Event detail must be a dictionary")

    complaint_id = detail.get("complaintId")
    if not isinstance(complaint_id, str) or not complaint_id.strip():
        raise ValueError("complaintId must be a non-empty string")

    normalized = {}

    for field, allowed_values in (
        ("urgency", URGENCY_VALUES),
        ("sentiment", SENTIMENT_VALUES),
        ("category", CATEGORY_VALUES),
    ):
        value = detail.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")

        value = value.strip().lower()

        if value not in allowed_values:
            raise ValueError(
                f"{field} must be one of: {sorted(allowed_values)}"
            )

        normalized[field] = value

    pii_detected = detail.get("piiDetected")
    if not isinstance(pii_detected, bool):
        raise ValueError("piiDetected must be a boolean")

    manual_review = detail.get("manualReview", False)
    if not isinstance(manual_review, bool):
        raise ValueError("manualReview must be a boolean")

    return {
        "complaintId": complaint_id.strip(),
        "urgency": normalized["urgency"],
        "sentiment": normalized["sentiment"],
        "category": normalized["category"],
        "piiDetected": pii_detected,
        "manualReview": manual_review,
    }


def _is_enabled(env_name, default=True):
    value = os.getenv(env_name, str(default).lower()).strip().lower()
    return value in {"1", "true", "yes", "on"}


def evaluate_escalation_rules(analysis):
    reasons = []

    if _is_enabled("RULE_URGENCY_HIGH", True) and analysis["urgency"] == "high":
        reasons.append("urgency_high")

    if _is_enabled("RULE_NEGATIVE_COMPLIANCE", True):
        if analysis["sentiment"] == "negative" and analysis["category"] == "compliance":
            reasons.append("negative_compliance")

    if _is_enabled("RULE_PII_AND_NOT_LOW", True):
        if analysis["piiDetected"] and analysis["urgency"] != "low":
            reasons.append("pii_and_urgency_not_low")

    if analysis.get("manualReview", False):
        reasons.append("manual_review")

    return {"shouldEscalate": len(reasons) > 0, "reasons": reasons}


def persist_action_result(complaint_id, action_result):
    table_name = os.getenv("INSIGHTS_TABLE_NAME", "")
    table = dynamodb_resource.Table(table_name)
    table.update_item(
        Key={"complaintId": complaint_id},
        UpdateExpression=(
            "SET actionMode = :actionMode, "
            "shouldEscalate = :shouldEscalate, "
            "actionReasons = :actionReasons, "
            "simulatedAction = :simulatedAction, "
            "actionProcessedAt = :actionProcessedAt, "
            "processingStatus = :processingStatus"
        ),
        ExpressionAttributeValues={
            ":actionMode": action_result["actionMode"],
            ":shouldEscalate": action_result["shouldEscalate"],
            ":actionReasons": action_result["reasons"],
            ":simulatedAction": action_result["simulatedAction"],
            ":actionProcessedAt": action_result["processedAt"],
            ":processingStatus": action_result["processingStatus"],
        },
        ConditionExpression="attribute_exists(complaintId)",
    )


def persist_failure_status(complaint_id, processing_status):
    if not complaint_id:
        return

    table_name = os.getenv("INSIGHTS_TABLE_NAME", "")
    table = dynamodb_resource.Table(table_name)
    table.update_item(
        Key={"complaintId": complaint_id},
        UpdateExpression="SET processingStatus = :processingStatus",
        ExpressionAttributeValues={":processingStatus": processing_status},
        ConditionExpression="attribute_exists(complaintId)",
    )


def lambda_handler(event, _context):
    now = datetime.now(timezone.utc).isoformat()
    action_mode = os.getenv("ACTION_MODE", "simulate")
    analysis = normalize_detail(event)

    try:
        decision = evaluate_escalation_rules(analysis)

        simulated_action = "escalate_case" if decision["shouldEscalate"] else "no_escalation"
        processing_status = "ACTIONED"

        result = {
            "status": "ok",
            "complaintId": analysis["complaintId"],
            "actionMode": action_mode,
            "shouldEscalate": decision["shouldEscalate"],
            "reasons": decision["reasons"],
            "simulatedAction": simulated_action,
            "processingStatus": processing_status,
            "processedAt": now,
        }
        persist_action_result(analysis["complaintId"], result)

        log(
            "INFO",
            "Action evaluated",
            complaintId=analysis["complaintId"],
            actionMode=action_mode,
            urgency=analysis["urgency"],
            sentiment=analysis["sentiment"],
            category=analysis["category"],
            piiDetected=analysis["piiDetected"],
            shouldEscalate=decision["shouldEscalate"],
            reasons=decision["reasons"],
            simulatedAction=simulated_action,
            processingStatus=processing_status,
            processedAt=now,
        )

        return result
    except (ClientError, BotoCoreError) as exc:
        log(
            "ERROR",
            "Action persistence failed",
            complaintId=analysis["complaintId"],
            errorType=type(exc).__name__,
            error=str(exc),
        )
        try:
            persist_failure_status(analysis["complaintId"], "FAILED_ACTION")
        except (ClientError, BotoCoreError):
            log(
                "WARNING",
                "Failed to persist action failure status",
                complaintId=analysis["complaintId"],
            )
        raise
    except Exception as exc:
        log(
            "ERROR",
            "Action unexpected failure",
            complaintId=analysis["complaintId"],
            errorType=type(exc).__name__,
            error=str(exc),
        )
        try:
            persist_failure_status(analysis["complaintId"], "FAILED_ACTION")
        except (ClientError, BotoCoreError):
            log(
                "WARNING",
                "Failed to persist action failure status",
                complaintId=analysis["complaintId"],
            )
        raise
