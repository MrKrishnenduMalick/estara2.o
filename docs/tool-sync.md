# Tool sync

Priya's 15 tools live in `backend/app/vapi/tools.py`. The sync creates them in your Vapi account
as **Function** tools, using Vapi's Tools API, and attaches them to the assistant by ID
(`model.toolIds`). Each tool points to `PUBLIC_BASE_URL/api/vapi/tools` with the Bearer credential.

The tools are:

- search_properties
- recommend_properties
- compare_properties
- get_property_details
- get_buyer_profile
- update_buyer_profile
- record_insight
- qualify_buyer
- get_visit_slots
- book_site_visit
- change_site_visit
- request_callback
- create_follow_up
- transfer_to_human
- get_faq_answer

The sync also attaches Vapi's built-in endCall tool.

## From the dashboard (easiest)

Sign in as **owner@estara-demo.com**: syncing needs the administrator. Then open **Voice tools**.

1. **Test the gateway.** This calls every tool through ESTARA's own endpoint, with the secret,
   and records pass or fail. It works even before Vapi is set up.
2. **Sync to Vapi.**
   - It creates the tools that are missing and updates the ones that changed.
   - It deletes old ESTARA tools that point at this server and are no longer used.
   - It attaches all of them, sets the prompt, greeting, call events and limits on the assistant,
     and records each tool's Vapi ID.
3. **Verify in Vapi.** This reads the tools back from Vapi and reports any difference ("drift"),
   for example after someone edits a tool by hand.

After a real call, the **Used on a real call** column shows when each tool last answered Vapi.
That is the only proof that live voice works end to end.

## From a terminal

On your computer, with the Render values in `backend\.env`:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.vapi.sync sync     # create or update, then attach
python -m app.vapi.sync verify   # compare Vapi with ESTARA
python -m app.vapi.sync test     # call every tool through the gateway
python -m app.vapi.sync all      # all three
```

## When to sync again

Sync again after any of these:

- changing a tool or the prompt in code
- changing `PUBLIC_BASE_URL`
- changing the credential
- pointing at a different assistant

Running it again is safe, because an unchanged tool is left alone.
