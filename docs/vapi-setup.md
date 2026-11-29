# Vapi setup (live voice)

Live voice is optional: without it, the website offers the simulated call, which uses the same
tools and data. Vapi's free credit is enough for a demo. When the credit runs out, a call fails to
start, the website pauses live voice for 6 hours and offers the simulated call instead.

Vapi's dashboard changes from time to time. If a menu name below differs, look for the same idea
nearby.

1. **Create the assistant.**
   1. In dashboard.vapi.ai, choose **Assistants**, then **Create assistant**, and start blank.
   2. Name it "Priya, ESTARA".
   3. Pick the model, voice and transcriber you like. ESTARA leaves those to you and keeps them
      when it syncs.
   4. Copy the assistant's ID.
2. **Copy the keys.** Under **API Keys**, copy:
   - the **private key**, which becomes `VAPI_API_KEY`. It is for the server only.
   - the **public key**, which becomes `VAPI_PUBLIC_KEY`. Under the public key's settings, restrict
     its allowed origins to your website address, for example `https://estara-web.onrender.com`,
     so nobody else can use it.
3. **Store the tool secret as a credential.**
   1. In Render, open **estara-api**, then **Environment**, and reveal `VAPI_WEBHOOK_SECRET`.
      Render generated it.
   2. In Vapi, open **Integrations** (or **Credentials**) and add a custom credential of type
      **Bearer token**. Paste that secret as the token.
   3. Copy the credential's ID. It becomes `VAPI_CREDENTIAL_ID`.

   Vapi then sends `Authorization: Bearer <secret>` with every tool call, and the API refuses calls
   without it.
4. **Set the values on Render.**
   1. In **estara-api**, open **Environment**.
   2. Set `VAPI_API_KEY`, `VAPI_PUBLIC_KEY`, `VAPI_ASSISTANT_ID` and `VAPI_CREDENTIAL_ID`.
   3. Save. The service restarts.
5. **Sync the tools.** Follow [tool-sync.md](tool-sync.md).
6. **Try a call.** Open *Talk to Priya*, then **Start voice call**, and allow the microphone.

**What the sync sets on the assistant**

Don't edit these by hand in Vapi; the next sync overwrites them:

- the system prompt (`estara-prompt-v4`) and the first message
- the ESTARA function tools (including sales intelligence, location intelligence and property analysis) and Vapi's built-in end-call tool, each with its own short
  "while I check" line. Background saves are silent, replacing Vapi's default "Hold on a sec".
- the server address for call events (`/api/vapi/events`)
- the maximum call length (`MAX_CALL_SECONDS`, 5 minutes by default)
- the end-of-call analysis

**Limits on the demo**

- 5 minutes per call.
- 40 live calls a day in total.
- 4 live calls per visitor an hour.

You can change these with `MAX_CALL_SECONDS`, `VOICE_CALLS_PER_DAY` and `VOICE_CALLS_PER_IP_HOUR`.
To switch live voice off, set `LIVE_VOICE_ENABLED=false`.


After the sales-intelligence upgrade, the managed tool set includes `sales_intelligence`,
`property_location_intelligence`, and `property_deep_analysis`. Use the existing sync command
rather than manually creating duplicate tools. See `docs/sales-intelligence-upgrade.md`.
