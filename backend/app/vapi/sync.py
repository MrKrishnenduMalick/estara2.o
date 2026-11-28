"""Vapi tool management: sync (create, update, delete, attach), verify (read Vapi back), test
(a real tool call for every tool through the gateway, rolled back).

    python -m app.vapi.sync sync | verify | test | all

Tools are Vapi *Function* tools created through POST /tool and attached to the assistant by
id (model.toolIds), so they appear in Vapi's Tools page."""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import sessionmaker
from app.models import Property, VapiTool
from app.settings import get_settings
from app.vapi.prompt import PROMPT_VERSION, first_message, system_prompt
from app.vapi.tools import DEFINITIONS, tool_messages

TOOLS_PATH, EVENTS_PATH = "/api/vapi/tools", "/api/vapi/events"
SUMMARY_SCHEMA = {
    "type": "object",
    "properties": {
        "customer_name": {"type": "string"},
        "budget": {"type": "string"},
        "locations": {"type": "string"},
        "property_type": {"type": "string"},
        "bedrooms": {"type": "string"},
        "purpose": {"type": "string"},
        "timeline": {"type": "string"},
        "objections": {"type": "array", "items": {"type": "string"}},
        "buying_signals": {"type": "array", "items": {"type": "string"}},
        "next_step": {"type": "string"},
    },
}


class VapiError(RuntimeError):
    pass


class VapiClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        s = get_settings()
        if s.vapi_api_key is None:
            raise VapiError("VAPI_API_KEY is not set (the private key, server only)")
        self.http = httpx.AsyncClient(
            base_url=s.vapi_base_url,
            timeout=20,
            transport=transport,
            headers={"Authorization": f"Bearer {s.vapi_api_key.get_secret_value()}"},
        )

    async def req(self, method: str, path: str, **kw: Any) -> Any:
        r = await self.http.request(method, path, **kw)
        if r.status_code >= 400:
            raise VapiError(f"Vapi {method} {path}: HTTP {r.status_code} {r.text[:300]}")
        return r.json() if r.content else None

    async def close(self) -> None:
        await self.http.aclose()


def base_url() -> str:
    s = get_settings()
    if not s.public_base_url:
        raise VapiError("PUBLIC_BASE_URL is not set (Render sets it from RENDER_EXTERNAL_URL)")
    return s.public_base_url.rstrip("/")


def server_block(path: str) -> dict[str, Any]:
    s = get_settings()
    if not s.vapi_credential_id:
        raise VapiError(
            "VAPI_CREDENTIAL_ID is not set: create a Bearer credential in Vapi "
            "(docs/vapi-setup.md) holding VAPI_WEBHOOK_SECRET"
        )
    return {"url": base_url() + path, "timeoutSeconds": 20, "credentialId": s.vapi_credential_id}


def tool_bodies() -> list[dict[str, Any]]:
    server = server_block(TOOLS_PATH)
    return [
        {
            "type": "function",
            "function": d,
            "server": server,
            "messages": tool_messages(d["name"]),
        }
        for d in DEFINITIONS
    ]


def fingerprint(body: dict[str, Any]) -> str:
    keep = {
        "function": body.get("function"),
        # Vapi may add its own fields to each message; compare only what ESTARA sets.
        "messages": [
            {"type": m.get("type"), "content": m.get("content", "")}
            for m in body.get("messages") or []
        ],
        "url": (body.get("server") or {}).get("url"),
        "credentialId": (body.get("server") or {}).get("credentialId"),
    }
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()


def _name(t: dict[str, Any]) -> str:
    return (t.get("function") or {}).get("name") or t.get("type") or ""


async def _rows(db: AsyncSession) -> dict[str, VapiTool]:
    rows = {r.name: r for r in await db.scalars(select(VapiTool))}
    for d in DEFINITIONS:
        if d["name"] not in rows:
            rows[d["name"]] = VapiTool(name=d["name"])
            db.add(rows[d["name"]])
    return rows


async def sync(db: AsyncSession, client: VapiClient) -> dict[str, Any]:
    s = get_settings()
    if not s.vapi_assistant_id:
        raise VapiError("VAPI_ASSISTANT_ID is not set: create the assistant in Vapi first")
    remote = await client.req("GET", "/tool", params={"limit": 1000}) or []
    by_name = {_name(t): t for t in remote}
    ours_url = base_url() + TOOLS_PATH
    rows = await _rows(db)
    created, updated, unchanged, deleted = [], [], [], []
    ids: list[str] = []
    for body in tool_bodies():
        name = body["function"]["name"]
        found = by_name.get(name)
        row = rows[name]
        if found is None:
            made = await client.req("POST", "/tool", json=body)
            row.vapi_tool_id = made["id"]
            created.append(name)
        else:
            row.vapi_tool_id = found["id"]
            if fingerprint(found) != fingerprint(body):
                await client.req(
                    "PATCH",
                    f"/tool/{found['id']}",
                    json={k: v for k, v in body.items() if k != "type"},
                )
                updated.append(name)
            else:
                unchanged.append(name)
        row.definition_hash = fingerprint(body)
        row.status, row.last_synced_at = "synced", datetime.now(UTC)
        ids.append(row.vapi_tool_id)
    defined = {d["name"] for d in DEFINITIONS}
    for t in remote:  # ESTARA tools that are no longer defined
        if (
            t.get("type") == "function"
            and _name(t) not in defined
            and (t.get("server") or {}).get("url") == ours_url
        ):
            await client.req("DELETE", f"/tool/{t['id']}")
            deleted.append(_name(t))
    end = next((t for t in remote if t.get("type") == "endCall"), None) or await client.req(
        "POST", "/tool", json={"type": "endCall"}
    )
    ids.append(end["id"])
    if s.human_transfer_number and not s.demo_mode:
        transfer = await client.req(
            "POST",
            "/tool",
            json={
                "type": "transferCall",
                "destinations": [{"type": "number", "number": s.human_transfer_number}],
            },
        )
        ids.append(transfer["id"])
    note = await attach(client, ids)
    for name in defined:
        rows[name].attached = True
    await db.commit()
    return {
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
        "deleted": deleted,
        "attached": len(ids),
        "note": note,
    }


async def attach(client: VapiClient, ids: list[str]) -> str | None:
    s = get_settings()
    assistant = await client.req("GET", f"/assistant/{s.vapi_assistant_id}")
    model = {
        k: v
        for k, v in (assistant.get("model") or {}).items()
        if k not in ("tools", "toolIds", "messages")
    }
    if not model.get("provider"):
        raise VapiError("The assistant has no model yet: choose one in the Vapi dashboard")
    model |= {"messages": [{"role": "system", "content": system_prompt()}], "toolIds": ids}
    patch = {
        "model": model,
        "firstMessage": first_message(),
        "server": server_block(EVENTS_PATH),
        "serverMessages": ["end-of-call-report", "status-update"],
        "maxDurationSeconds": s.max_call_seconds,
        "analysisPlan": {
            "summaryPlan": {"enabled": True},
            "structuredDataPlan": {"enabled": True, "schema": SUMMARY_SCHEMA},
        },
    }
    try:
        await client.req("PATCH", f"/assistant/{s.vapi_assistant_id}", json=patch)
        return None
    except VapiError as exc:  # older or newer Vapi shapes: keep everything but the analysis plan
        if "analysisPlan" not in str(exc):
            raise
        patch.pop("analysisPlan")
        await client.req("PATCH", f"/assistant/{s.vapi_assistant_id}", json=patch)
        return "Vapi refused analysisPlan; summaries come from ESTARA's own records"


async def verify(db: AsyncSession, client: VapiClient) -> dict[str, Any]:
    s = get_settings()
    remote = {_name(t): t for t in await client.req("GET", "/tool", params={"limit": 1000}) or []}
    assistant = await client.req("GET", f"/assistant/{s.vapi_assistant_id}")
    attached = set((assistant.get("model") or {}).get("toolIds") or [])
    rows = await _rows(db)
    report, ok_all = [], True
    for body in tool_bodies():
        name = body["function"]["name"]
        found, row, problems = remote.get(name), rows[name], []
        if found is None:
            problems.append("missing in Vapi")
        else:
            if fingerprint(found) != fingerprint(body):
                problems.append("definition differs from the repo (run sync)")
            if found["id"] not in attached:
                problems.append("not attached to the assistant")
        row.status = "verified" if not problems else ("missing" if found is None else "drift")
        row.attached = bool(found and found["id"] in attached)
        row.verify_detail, row.last_verified_at = problems, datetime.now(UTC)
        ok_all &= not problems
        report.append({"tool": name, "ok": not problems, "problems": problems})
    checks = {
        "assistant_prompt_current": PROMPT_VERSION in json.dumps(assistant.get("model") or {}),
        "assistant_events_url": (assistant.get("server") or {}).get("url")
        == base_url() + EVENTS_PATH,
        "end_call_attached": any(remote.get("endCall", {}).get("id") == i for i in attached),
    }
    await db.commit()
    return {"ok": ok_all and all(checks.values()), "tools": report, "assistant": checks}


SAMPLE_ARGS: dict[str, dict[str, Any]] = {
    "get_buyer_profile": {},
    "qualify_buyer": {},
    "search_properties": {"city": "Kolkata", "bedrooms": 3, "budget": "1.5 crore"},
    "recommend_properties": {"city": "Kolkata", "budget": "1.5 crore"},
    "update_buyer_profile": {"name": "Check Caller", "timeline": "in 3 months"},
    "record_insight": {
        "kind": "buying_signal",
        "category": "visit_interest",
        "detail": "check call",
    },
    "request_callback": {"preferred_time": "tomorrow evening", "phone": "+910000000000"},
    "create_follow_up": {"kind": "send_details", "note": "check call"},
    "transfer_to_human": {"reason": "check call"},
    "get_faq_answer": {"question": "What documents do I need to book?"},
    "change_site_visit": {"action": "details"},
}


async def test(
    db: AsyncSession, *, transport: httpx.AsyncBaseTransport | None = None, url: str | None = None
) -> dict[str, Any]:
    """Send one real tool-calls request per tool to the gateway (public address unless a
    transport is given). The check call id makes the gateway roll everything back."""
    s = get_settings()
    secret = s.vapi_webhook_secret.get_secret_value() if s.vapi_webhook_secret else ""
    codes = list(
        await db.scalars(
            select(Property.property_code)
            .where(Property.availability == "available", Property.project_id.is_not(None))
            .limit(2)
        )
    )
    args = dict(SAMPLE_ARGS)
    if len(codes) >= 2:
        args |= {
            "compare_properties": {"property_ids": codes},
            "get_property_details": {"property_id": codes[0]},
            "get_visit_slots": {"property_id": codes[0]},
            "book_site_visit": {
                "property_id": codes[0],
                "slot_id": str(uuid.uuid4()),
                "name": "Check",
                "phone": "+910000000000",
            },
        }
    target = url or (base_url() + TOOLS_PATH)
    rows = await _rows(db)
    report = []
    async with httpx.AsyncClient(timeout=30, transport=transport) as http:
        for d in DEFINITIONS:
            name = d["name"]
            body = {
                "message": {
                    "type": "tool-calls",
                    "call": {"id": f"estara-check-{uuid.uuid4()}", "type": "webCall"},
                    "toolCallList": [
                        {
                            "id": "check-1",
                            "type": "function",
                            "function": {"name": name, "arguments": args.get(name, {})},
                        }
                    ],
                }
            }
            try:
                r = await http.post(
                    target, json=body, headers={"Authorization": f"Bearer {secret}"}
                )
                result = (
                    json.loads(r.json()["results"][0]["result"])
                    if r.status_code == 200
                    else {"status": f"HTTP {r.status_code}"}
                )
            except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
                result = {"status": f"unreachable ({type(exc).__name__})"}
            ok = result.get("status") not in ("error",) and not str(
                result.get("status", "")
            ).startswith(("HTTP", "unreachable"))
            rows[name].last_test_at, rows[name].last_test_ok = datetime.now(UTC), ok
            report.append({"tool": name, "ok": ok, "status": result.get("status")})
    await db.commit()
    return {"ok": all(x["ok"] for x in report), "target": target, "tools": report}


async def main(argv: list[str]) -> int:
    action = argv[0] if argv else "all"
    async with sessionmaker()() as db:
        out: dict[str, Any] = {}
        if action in ("sync", "verify", "all"):
            client = VapiClient()
            try:
                if action in ("sync", "all"):
                    out["sync"] = await sync(db, client)
                if action in ("verify", "all"):
                    out["verify"] = await verify(db, client)
            finally:
                await client.close()
        if action in ("test", "all"):
            out["test"] = await test(db)
    print(json.dumps(out, indent=1, default=str))
    return 0 if all(v.get("ok", True) for v in out.values() if isinstance(v, dict)) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(main(sys.argv[1:])))
    except VapiError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
