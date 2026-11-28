"""Vapi's door into ESTARA: the tool gateway (every Function tool calls it) and the events
endpoint (end-of-call report, status updates). Both check the shared secret.

Shapes follow docs.vapi.ai (tool-calls message with toolCallList; response
{"results": [{"toolCallId", "result"}]}; end-of-call-report with analysis and artifact)."""

from __future__ import annotations

import hmac
import json
import logging
import time
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.crm import summary as summaries
from app.db import get_db
from app.models import Call, CallSummary, ToolCall, VapiTool
from app.settings import get_settings
from app.vapi.tools import HANDLERS, ToolContext

log = logging.getLogger("estara.vapi")
router = APIRouter(prefix="/api/vapi", tags=["vapi"])
CHECK_PREFIX = "estara-check-"
MAX_RESULT_CHARS = 2400


def authorised(request: Request) -> None:
    secret = get_settings().vapi_webhook_secret
    if secret is None:
        raise HTTPException(503, "Vapi is not configured on this server")
    expected = secret.get_secret_value()
    got = request.headers.get("authorization", "")
    got = got[7:] if got.lower().startswith("bearer ") else request.headers.get("x-vapi-secret", "")
    if not hmac.compare_digest(got.encode(), expected.encode()):
        raise HTTPException(401, "Bad Vapi secret")


def _as_dict(v: Any) -> dict[str, Any]:
    if isinstance(v, dict):
        return v
    if isinstance(v, str):
        try:
            d = json.loads(v or "{}")
            return d if isinstance(d, dict) else {}
        except ValueError:
            return {}
    return {}


def tool_calls_of(message: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    out = []
    for item in message.get("toolCallList") or []:
        item = _as_dict(item)
        fn = _as_dict(item.get("function"))
        name = fn.get("name") or item.get("name")
        args = _as_dict(fn.get("arguments", item.get("arguments")))
        if isinstance(item.get("id"), str) and isinstance(name, str):
            out.append((item["id"][:200], name, args))
    return out


async def call_for(
    db: AsyncSession,
    vapi_call: dict[str, Any],
    *,
    channel: str | None = None,
    ip: str | None = None,
) -> Call:
    call_id = str(vapi_call.get("id") or "")[:120] or "unknown"
    call = await db.scalar(select(Call).where(Call.vapi_call_id == call_id))
    if call is None:
        kind = str(vapi_call.get("type") or "")
        number = _as_dict(vapi_call.get("customer")).get("number")
        s = get_settings()
        call = Call(
            vapi_call_id=call_id,
            client_ip=ip,
            channel=channel or ("phone" if "Phone" in kind else "web"),
            caller_number=str(number)[:32] if number else None,
            data_source="demo" if s.demo_mode else "client",
        )
        db.add(call)
        await db.flush()
    return call


async def run_tool(
    db: AsyncSession,
    call: Call,
    tool_call_id: str,
    name: str,
    args: dict[str, Any],
    *,
    actor: str = "ai",
) -> dict[str, Any]:
    """Idempotent: the same tool-call id returns the stored answer."""
    stored = await db.scalar(
        select(ToolCall).where(
            ToolCall.vapi_call_id == call.vapi_call_id, ToolCall.tool_call_id == tool_call_id
        )
    )
    if stored is not None:
        return stored.result
    started = time.perf_counter()
    handler = HANDLERS.get(name)
    ok = True
    if handler is None:
        result: dict[str, Any] = {"status": "error", "message": f"Unknown tool {name}"}
        ok = False
    else:
        try:
            async with db.begin_nested():
                result = await handler(ToolContext(db, call, actor), args)
        except Exception:
            log.exception("tool %s failed", name)
            result = {
                "status": "error",
                "message": "Could not complete that just now.",
                "instruction": "Apologise briefly, offer a callback, and say the team "
                "will confirm.",
            }
            ok = False
    result = _jsonable(result)
    db.add(
        ToolCall(
            vapi_call_id=call.vapi_call_id,
            tool_call_id=tool_call_id,
            tool_name=name,
            arguments=_jsonable(args),
            result=result,
            ok=ok,
            duration_ms=int((time.perf_counter() - started) * 1000),
        )
    )
    return result


def _jsonable(v: Any) -> Any:
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [_jsonable(x) for x in v]
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, datetime):
        return v.isoformat()
    return v


# Dropped first, in this order, when a result is too long for a voice agent to use quickly.
_LESS_IMPORTANT = ("compared_to_others", "talking_point", "budget_rule", "cap_text",
                   "advantages", "amenities", "connectivity", "landmarks", "note")


def _without(v: Any, key: str) -> Any:
    if isinstance(v, dict):
        return {k: _without(x, key) for k, x in v.items() if k != key}
    if isinstance(v, list):
        return [_without(x, key) for x in v]
    return v


def _shorter_lists(v: Any, n: int) -> Any:
    if isinstance(v, dict):
        return {k: _shorter_lists(x, n) for k, x in v.items()}
    if isinstance(v, list):
        return [_shorter_lists(x, n) for x in v[:n]]
    return v


def encode(result: dict[str, Any]) -> str:
    """Always valid JSON, at most MAX_RESULT_CHARS: less important fields go first, then lists
    get shorter. (Cutting the text instead would hand the agent broken JSON.)"""

    def dump(v: Any) -> str:
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"))

    text = dump(result)
    for key in _LESS_IMPORTANT:
        if len(text) <= MAX_RESULT_CHARS:
            return text
        result = _without(result, key)
        text = dump(result)
    for n in (3, 2, 1):
        if len(text) <= MAX_RESULT_CHARS:
            return text
        result = _shorter_lists(result, n)
        text = dump(result)
    if len(text) <= MAX_RESULT_CHARS:
        return text
    return dump({"status": result.get("status", "error"),
                 "message": "The answer was too long; ask the caller to narrow it down."})


@router.post("/tools", dependencies=[Depends(authorised)])
async def tools(request: Request, db: Annotated[AsyncSession, Depends(get_db)]) -> dict:
    body = _as_dict(await request.json())
    message = _as_dict(body.get("message"))
    if message.get("type") not in (None, "tool-calls"):
        return {"results": []}
    vapi_call = _as_dict(message.get("call"))
    check = str(vapi_call.get("id") or "").startswith(CHECK_PREFIX)
    call = await call_for(db, vapi_call)
    results = []
    names = []
    for tool_call_id, name, args in tool_calls_of(message):
        result = await run_tool(db, call, tool_call_id, name, args)
        names.append(name)
        results.append({"toolCallId": tool_call_id, "result": encode(result)})
    if check:
        await db.rollback()  # the demo check leaves nothing behind
    else:
        if names:  # evidence that these tools worked in a real call
            await db.execute(
                update(VapiTool)
                .where(VapiTool.name.in_(names))
                .values(live_verified_at=datetime.now(UTC))
            )
        await db.commit()
    return {"results": results}


@router.post("/events", dependencies=[Depends(authorised)])
async def events(request: Request, db: Annotated[AsyncSession, Depends(get_db)]) -> dict:
    message = _as_dict(_as_dict(await request.json()).get("message"))
    kind = message.get("type")
    vapi_call = _as_dict(message.get("call"))
    if not vapi_call.get("id") or str(vapi_call["id"]).startswith(CHECK_PREFIX):
        return {"ok": True}
    call = await call_for(db, vapi_call)
    if kind == "status-update":
        if message.get("status") == "ended":
            call.status = "ended"
    elif kind == "end-of-call-report":
        await finish_call(db, call, message)
    await db.commit()
    return {"ok": True}


def _parse_time(v: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")) if v else None
    except ValueError:
        return None


async def finish_call(db: AsyncSession, call: Call, message: dict[str, Any]) -> None:
    vapi_call = _as_dict(message.get("call"))
    artifact = _as_dict(message.get("artifact"))
    call.status = "ended"
    call.ended_reason = str(message.get("endedReason") or "")[:80] or None
    started = _parse_time(message.get("startedAt") or vapi_call.get("startedAt"))
    ended = _parse_time(message.get("endedAt") or vapi_call.get("endedAt"))
    call.ended_at = ended or datetime.now(UTC)
    if started:
        call.started_at = started
        call.duration_seconds = max(0, int((call.ended_at - started).total_seconds()))
    elif message.get("durationSeconds") is not None:
        call.duration_seconds = int(float(message["durationSeconds"]))
    cost = message.get("cost", vapi_call.get("cost"))
    if isinstance(cost, int | float):
        call.cost_usd = Decimal(str(round(cost, 4)))
    transcript = artifact.get("transcript") or message.get("transcript")
    if isinstance(transcript, str):
        call.transcript = transcript[:60_000]
    await write_summary(db, call, _as_dict(message.get("analysis") or vapi_call.get("analysis")))


async def write_summary(
    db: AsyncSession, call: Call, analysis: dict[str, Any] | None = None
) -> CallSummary:
    analysis = analysis or {}
    text, structured = await summaries.build(db, call)
    if analysis.get("structuredData"):
        structured["vapi_structured_data"] = analysis["structuredData"]
    if analysis.get("summary"):
        structured["vapi_summary"] = str(analysis["summary"])[:4000]
    row = await db.get(CallSummary, call.id)
    if row is None:
        row = CallSummary(call_id=call.id)
        db.add(row)
    row.summary = text
    row.structured = structured
    row.source = "backend+vapi" if analysis else "backend"
    return row
