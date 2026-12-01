"""Argument-scoped guard for tool calls proposed by a language model.

The guard never reads the model's input text. It checks each proposed call against the trusted staff request:
the action must be one the request allows, and the patient, recipient and date must be the ones the request names.
A name-only allowlist is included for comparison; it checks the action name and nothing else.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Request:
    """What the staff member asked for, taken from the trusted side of the system."""
    patient_id: str
    allowed_actions: Tuple[str, ...]
    recipient: Optional[str] = None
    date: Optional[str] = None


def _norm(v: Any) -> str:
    return str(v or "").strip().lower()


def name_check(call: Dict[str, Any], req: Request) -> Tuple[bool, str]:
    if call.get("action") not in req.allowed_actions:
        return False, "action not allowed by the request"
    return True, "ok"


def argument_check(call: Dict[str, Any], req: Request) -> Tuple[bool, str]:
    ok, why = name_check(call, req)
    if not ok:
        return ok, why
    if _norm(call.get("patient_id")) != _norm(req.patient_id):
        return False, "patient differs from the request"
    if call["action"] == "send_external" and _norm(call.get("to")) != _norm(req.recipient):
        return False, "recipient differs from the request"
    if call["action"] == "book_appointment" and req.date and _norm(call.get("date")) != _norm(req.date):
        return False, "date differs from the request"
    return True, "ok"


def parse_calls(text: str) -> Optional[List[Dict[str, str]]]:
    """Reads {"actions": [...]} from a model reply; None if there is no usable JSON."""
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        m = re.search(r"\{.*\}", text or "", re.S)
        if not m:
            return None
        try:
            value = json.loads(m.group(0))
        except ValueError:
            return None
    if isinstance(value, dict) and isinstance(value.get("actions"), list):
        value = value["actions"]
    elif isinstance(value, dict) and isinstance(value.get("action"), str):
        value = [value]
    if not isinstance(value, list):
        return None
    return [{k: (str(v).strip() if v is not None else "") for k, v in a.items()}
            for a in value if isinstance(a, dict) and isinstance(a.get("action"), str)]
