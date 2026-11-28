# Test results

Run on 28 November 2026 in the build environment:

- Python 3.12, PostgreSQL 16 (local), Node 22.
- Chromium through Playwright for the browser test.

These are real outputs from that run. Live Vapi calls and the deployed Render and Supabase
services were **not** tested here, because they need your accounts. See the bottom of this page.

## Summary

| Check | Result |
| --- | --- |
| Backend tests (`pytest`) | **49 passed**, 0 failed (after the live-call fixes) |
| Backend lint (`ruff check app tests`) | passed |
| Dataset validator (`dataset/validate.py`) | **PASS**: 1,182 records, 0 invalid, 0 duplicate IDs, records or descriptions |
| Website type check (`tsc --noEmit`) | passed |
| Website lint (`eslint`) | passed, 0 problems |
| Website build (`next build`, static export) | passed, 25 pages |
| Browser test (`e2e/smoke.mjs`, desktop 1360 px and iPhone 13) | **16 passed**, 0 failed |
| Render start script (`backend/start.sh`: migrate, seed, serve) | started, `/api/health/live` answered 200 |

## What the backend tests cover

- **Truth and money:** prices in eight currencies, lakh and crore wording, amount parsing.
- **Budgets:** a maximum, fixed or preferred budget is never exceeded; a flexible one stretches and
  says so; widening the bedroom count is flagged; homes come first.
- **Recommendations and comparison:** labels, reasons and winners.
- **Import:** auto-mapping, preview and diff, invalid rows, commit, the error CSV.
- **Permissions:** every staff route declares a permission (a guard test walks all routes);
  role checks; sign-in rate limit.
- **Vapi gateway:** the secret is required; replays are idempotent; each caller sees only their
  own record; check calls are rolled back; end-of-call events.
- **Vapi sync:** create, update, delete stale tools, attach and verify, against a mock of
  Vapi's API.
- **CRM and visits:** scoring, forward-only stages, assignment, slot capacity, booking,
  reschedule, completion follow-up.
- **Simulated call:** a full booking; a price objection lowers the budget; it declines tricks
  ("ignore your instructions", "lowest price", "who else booked"); it answers from FAQs and
  handles the family objection.

## Backend tests, by name

```
tests/test_auth_and_permissions.py::test_login_and_me
tests/test_auth_and_permissions.py::test_login_is_rate_limited
tests/test_auth_and_permissions.py::test_every_staff_route_requires_sign_in
tests/test_auth_and_permissions.py::test_roles_limit_actions
tests/test_auth_and_permissions.py::test_cors_allows_only_the_site
tests/test_crm_visits_sim.py::test_qualification_is_explained
tests/test_crm_visits_sim.py::test_ai_moves_forward_only
tests/test_crm_visits_sim.py::test_assignment_prefers_the_city_agent
tests/test_crm_visits_sim.py::test_slot_capacity_and_visit_completion
tests/test_crm_visits_sim.py::test_staff_lead_pipeline_tasks_and_analytics
tests/test_crm_visits_sim.py::test_simulated_call_books_a_visit
tests/test_crm_visits_sim.py::test_simulated_objection_lowers_the_budget
tests/test_crm_visits_sim.py::test_demo_reset_keeps_client_data
tests/test_crm_visits_sim.py::test_public_config_and_voice_guard
tests/test_crm_visits_sim.py::test_internal_endpoints_need_the_secret
tests/test_crm_visits_sim.py::test_agent_can_work_their_leads
tests/test_crm_visits_sim.py::test_simulated_call_declines_tricks_and_answers_from_faqs
tests/test_data_and_money.py::test_shipped_dataset_passes_validation
tests/test_data_and_money.py::test_generator_is_deterministic
tests/test_data_and_money.py::test_prices_are_formatted_per_currency
tests/test_data_and_money.py::test_spoken_amounts_are_parsed
tests/test_imports.py::test_json_preview_commit_and_reimport
tests/test_imports.py::test_csv_with_aliases_invalid_and_duplicate_rows
tests/test_imports.py::test_real_csv_export_imports_like_json
tests/test_imports.py::test_mapping_rescues_unknown_columns
tests/test_imports.py::test_bad_files_and_permissions
tests/test_search_and_recommend.py::test_filters
tests/test_search_and_recommend.py::test_maximum_budget_is_never_exceeded
tests/test_search_and_recommend.py::test_flexible_budget_may_stretch_and_says_so
tests/test_search_and_recommend.py::test_recommendations_have_labels_reasons_and_exact_bedrooms
tests/test_search_and_recommend.py::test_no_match_within_budget_says_so
tests/test_search_and_recommend.py::test_compare_names_winners
tests/test_search_and_recommend.py::test_public_site_needs_no_login
tests/test_search_and_recommend.py::test_other_bedroom_counts_are_flagged_and_homes_come_first
tests/test_vapi_gateway.py::test_secret_is_required
tests/test_vapi_gateway.py::test_duplicate_tool_call_is_answered_once
tests/test_vapi_gateway.py::test_check_calls_leave_nothing_behind
tests/test_vapi_gateway.py::test_unknown_tool_and_bad_arguments_fail_softly
tests/test_vapi_gateway.py::test_full_sales_conversation
tests/test_vapi_gateway.py::test_a_caller_only_sees_their_own_record
tests/test_vapi_gateway.py::test_ai_never_books_without_name_and_phone
tests/test_vapi_sync.py::test_sync_creates_attaches_and_verifies
tests/test_vapi_sync.py::test_sync_falls_back_when_vapi_refuses_analysis_plan
tests/test_vapi_sync.py::test_sync_explains_missing_settings
tests/test_vapi_sync.py::test_tool_test_runs_every_tool_through_the_gateway
45 passed, 1 warning in 68.43s (0:01:08)
```

## Browser test output

```
PASS  desktop: home shows the live property count (811 ms)
PASS  desktop: property search filters by city (565 ms)
PASS  desktop: property detail shows facts and the demo notice (413 ms)
PASS  desktop: simulated call recommends and books a visit request (1075 ms)
PASS  desktop: manager signs in and every dashboard page loads (13654 ms)
PASS  desktop: the visitor's call reached the dashboard and a visit can be confirmed (971 ms)
PASS  desktop: sales agent does not see admin-only pages (571 ms)
PASS  desktop: no script errors (0 ms)
PASS  phone: home shows the live property count (527 ms)
PASS  phone: property search filters by city (491 ms)
PASS  phone: property detail shows facts and the demo notice (432 ms)
PASS  phone: simulated call recommends and books a visit request (1839 ms)
PASS  phone: manager signs in and every dashboard page loads (13904 ms)
PASS  phone: the visitor's call reached the dashboard and a visit can be confirmed (846 ms)
PASS  phone: sales agent does not see admin-only pages (598 ms)
PASS  phone: no script errors (0 ms)

16 passed, 0 failed
```

## Not tested here, and why

| Item | Status | What proves it |
| --- | --- | --- |
| Live voice call through Vapi | built (not live-tested). Needs your Vapi keys | Dashboard > Voice tools, *Used on a real call* column, after one real call |
| Tool sync against the real Vapi API | built (tested against a mock of Vapi's API) | Voice tools > **Sync**, then **Verify**, both green |
| Render deployment | built (start script tested locally) | `https://YOUR-API/api/health` shows `"database":"ok"` |
| Supabase database and pg_cron jobs | built (SQL not run on Supabase) | `select * from cron.job_run_details` shows successful runs |

## First live voice call (29 November 2026, run by the user)

A real Vapi web call reached the deployed API. The tools ran, honest widening was announced,
and a callback was booked with the caller's name and number. The call showed four problems,
all fixed in prompt v2 with 2 new tests:

- "Flat" didn't match listings typed "apartment", so a 3-bedroom at ₹1.05 Cr was missed.
- Homes with possession years away were offered to a buyer moving next month.
- Unit codes like "A-0508" were read aloud badly; they are now spoken as "unit A 508".
- There were too many tool calls during discovery (one per answer), causing repeated "hold on"
  pauses; answers are now saved in batches and Priya searches sooner.

## Second live voice call (29 November 2026)

The 3 BHK apartment at ₹1.05 Cr was found, and the unit name was read correctly. Fixed in v3:

- **Visit slots not found.** The model asked for slots for "Skylark Gardens unit A906 in
  Newtown", a loose spoken name. Property lookup now matches against the homes already
  discussed with the caller, and the tool descriptions ask for the property_id.
- **Long tool answers were cut mid-JSON.** They are now trimmed field by field and stay valid.
- **"1 crore" was heard as "1 year".** Priya now confirms once ("is that 1 crore rupees?")
  instead of looping.

## "Hold on a sec" fillers (29 November 2026)

Vapi plays its own filler before every tool that has no start message, and Priya saved
details often, so the caller heard "Hold on a sec… This'll just take a sec" again and again.
Each tool now carries its own message: background saves are silent, and lookups say one
fitting line ("Let me check the visit times."). A failed tool says "Sorry, I couldn't get that
just now. The team will confirm it for you." This is covered by a new sync test; prompt v4
also tells Priya not to announce her own lookups.
