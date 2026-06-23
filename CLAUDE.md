# CLAUDE.md — Show Intelligence Platform (#21)

> **App code**: `SIP` · **Suite**: B — Media & Content Studio · **Phase**: TBD
> Place this file at `apps/sip/CLAUDE.md` in the monorepo.
> Read the root `/CLAUDE.md` first for platform-wide conventions; this file adds what's specific to this app.

---

## 1. What this app is

End-to-end content production intelligence platform for Politikos. A 14-module pipeline that takes raw data — collected daily from X (Twitter) and 30+ sources — and carries it all the way through trend discovery, show format selection, 3-stage approval, pre-production, production, post-production, 3-gate broadcast clearance, multi-platform publishing, and performance analytics. Every module feeds the next; nothing enters production without completing the prior stage.

Sequenced in Suite B because it unifies and replaces the fragmented tools currently used for show planning, guest management, and content distribution. The pipeline enforces editorial discipline — every show must be justified in writing before a single minute of production begins.

**This app is self-contained.** Unlike the other 18 apps that consume the shared `foundation/` services at the repo root, SIP owns its own F1–F9 foundation in `apps/sip/foundation/`. This reflects the standalone nature of the content intelligence pipeline, which operates independently of the HR, citizen, and commercial workflows.

## 2. Users and roles

Users:

- Content leads — daily intelligence review, trend selection, show brief creation, format justification
- Research team — data bank management, fact-checking, research enhancement documents
- Executive producers — editorial approval, script sign-off, broadcast gate, show portfolio oversight
- Production managers — pre-production planning, crew, equipment, call sheets
- Legal team — broadcast legal gate (defamation, copyright, regulatory compliance)
- Distribution leads — publishing decisions, platform justification, timing, scheduling
- Analytics leads — performance dashboards, weekly reviews, SOP update triggers
- Editors — post-production edit pipeline, QC sign-off
- Anchors / hosts — script review, shoot day execution
- Guest managers — guest profiles, confirmations, briefs, question banks
- Trainers — SOP documentation, training video library, onboarding
- Leadership — show portfolio read-only, performance dashboards

Keycloak roles used by this app:

| Role | Description |
|------|-------------|
| `platform_admin` | Full access to all 14 modules |
| `content_lead` | M01–M06: intelligence, trends, show brief, approval stage 1 |
| `research_lead` | M01–M02, M07: data bank, fact-check, research enhancement |
| `executive_producer` | M06–M10: editorial approval, pre-production, broadcast sign-off |
| `production_manager` | M07–M09: pre-production, production, post-production |
| `legal_team` | M10: broadcast legal gate only |
| `distribution_lead` | M11–M12: publishing engine and posting decisions |
| `analytics_lead` | M13: performance analytics and dashboard |
| `editor` | M09: post-production edit pipeline |
| `anchor` | M07–M08: script review and shoot day |
| `guest_manager` | M07: guest profile system |
| `trainer` | M14: SOP and training module |

## 3. Directory layout

```
apps/sip/
├── CLAUDE.md                          ← you are here
├── README.md
├── foundation/                        ← SIP-owned F1–F9 (not shared with other apps)
│   ├── f1-sso/                        ← Keycloak OIDC for all SIP roles
│   ├── f2-notifications/              ← Email, WhatsApp, SMS alerts
│   ├── f3-files/                      ← Scripts, footage, research docs, SOP videos
│   ├── f4-master-data/                ← Guests, crew, formats, platforms, sources
│   ├── f5-audit/                      ← Immutable approval and publish audit log
│   ├── f6-ai-service/                 ← AI classification, trend scoring, brief assist
│   ├── f7-workflow/                   ← 3-stage show approval + 3-gate broadcast approval
│   ├── f8-reporting/                  ← Metabase embed for M13 analytics
│   └── f9-observability/              ← Logs, metrics, traces across all 14 modules
├── modules/                           ← The 14 pipeline modules
│   ├── m01-daily-intelligence/        ← Data collection from X + 30+ sources
│   ├── m02-content-data-bank/         ← Verified knowledge repository with AI tags
│   ├── m03-trend-discovery/           ← Trend scoring and daily dashboard
│   ├── m04-show-format-library/       ← Format catalog and selection logic
│   ├── m05-content-show-mapping/      ← Show brief builder (5-question engine)
│   ├── m06-show-approval-workflow/    ← 3-stage sign-off (Content → Editorial → Mgmt)
│   ├── m07-pre-production/            ← Research, scripts, guests, crew, call sheets
│   ├── m08-production/                ← Equipment checklists and shoot day ops
│   ├── m09-post-production/           ← 4-level edit pipeline and QC
│   ├── m10-broadcast-approval/        ← Legal + Editorial + Management gates
│   ├── m11-publishing/                ← Multi-platform version, schedule, publish
│   ├── m12-posting-decision/          ← Platform justification and timing engine
│   ├── m13-performance-analytics/     ← Reach, retention, engagement, growth
│   └── m14-training-sop/             ← SOPs, manuals, checklists, training videos
├── backend/
│   ├── app/
│   │   ├── main.py                    ← FastAPI entrypoint
│   │   ├── api/v1/                    ← route modules (one per pipeline module)
│   │   ├── core/                      ← config, security, logging
│   │   ├── db/                        ← SQLAlchemy base, session, migrations
│   │   ├── models/                    ← SQLAlchemy 2.0 models
│   │   ├── schemas/                   ← Pydantic v2 schemas
│   │   ├── services/                  ← business logic per module
│   │   ├── workers/                   ← Celery tasks (ingestion, scoring, publishing)
│   │   └── integrations/              ← SIP-owned F1–F9 foundation clients
│   ├── tests/
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── alembic.ini
├── frontend/
│   ├── app/                           ← Next.js App Router pages
│   ├── components/
│   ├── lib/
│   ├── messages/                      ← i18n: en.json, te.json
│   ├── tests/
│   └── package.json
└── shared/                            ← shared types (codegen from OpenAPI)
```

## 4. Data model

Entities owned by this app:

- IntelligenceSource (id, name, type, url, language, region, reliability_grade, active)
- ContentItem (id, source_id, title, body, published_at, ingested_at, fact_check_status)
- ContentTag (item_id, topic, category, keywords[], sentiment, target_audience, complexity, evergreen_score, show_suitability_score)
- TrendScore (item_id, search_volume_score, x_engagement_score, news_frequency_score, public_impact_score, educational_value_score, national_importance_score, longevity_type, composite_score, scored_at)
- ShowFormat (id, name, purpose, ideal_duration_min, ideal_duration_max, guest_count_min, guest_count_max, best_for)
- ShowBrief (id, content_item_id, format_id, why_selected, why_now, why_important, what_impact, what_awareness, audience_profile, status, created_by)
- GuestProfile (id, name, title, domain_expertise[], social_presence, previous_appearances, on_camera_comfort, language_preference)
- ShowApproval (id, show_brief_id, stage, checklist_snapshot, approved_by, approved_at, status)
- ProductionJob (id, show_brief_id, research_doc_ref, script_version, crew_confirmed, shoot_date, status)
- EditStage (id, production_job_id, level, output_file_ref, signed_off_by, signed_off_at)
- BroadcastApproval (id, production_job_id, gate, checklist_snapshot, cleared_by, cleared_at)
- PublishJob (id, production_job_id, platform, version_file_ref, scheduled_at, published_at, justification)
- PerformanceMetric (id, publish_job_id, reach, watch_time_pct, retention_rate, shares, comments, ctr, new_followers, captured_at)
- SopDocument (id, module_ref, layer, title, version, content_file_ref, published_at, supersedes_id)

Schema conventions per the root CLAUDE.md (§7): UUID primary keys, `created_at`/`updated_at` on every table, per-app Postgres schema (`sip`).

## 5. Foundation service usage

Each row reflects how *this* app uses the foundation. See root CLAUDE.md §9 for usage patterns. Note: SIP owns its own F1–F9 at `apps/sip/foundation/` rather than consuming the shared root `foundation/`.

| Service | Use in this app |
|---------|-----------------|
| **F1 SSO** | Auth for all 12 SIP roles via Keycloak OIDC; role claims drive module-level access control |
| **F2 Notifications** | Approval stage transitions, broadcast gate alerts, publishing confirmations, analytics threshold breaches via email + WhatsApp |
| **F3 File** | Research documents, scripts (all 7 draft versions), raw footage references, edited masters, guest briefs, SOP documents, training videos |
| **F4 Master Data** | Guest profiles, crew profiles, show format catalog, platform catalog, content categories (20), intelligence source registry |
| **F5 Audit** | Every approval checklist sign-off, every broadcast gate clearance, every publish action, every SOP version logged with actor + timestamp + before/after |
| **F6 AI** | Content item auto-classification (M02), trend composite scoring (M03), show brief generation assistance (M05), guest recommendation engine (M05), format selection assistance (M04), post-show performance insights (M13) |
| **F7 Workflow** | 3-stage show approval (M06: Content → Editorial → Management) and 3-gate broadcast approval (M10: Legal → Editorial → Management) — sequential, no skipping |
| **F8 Reporting** | M13 performance analytics dashboard embedded via Metabase; weekly show performance, top topics, guest ratings, format benchmarks |
| **F9 Observability** | Structured JSON logs, Prometheus metrics, OpenTelemetry traces for all 14 modules; correlation ID propagated across the full pipeline |

## 6. AI features

All AI features route through **F6 (SIP's own AI Service Layer)**. Never call any LLM directly from module code. See root CLAUDE.md §10 for the canonical F6 call pattern.

### Features

- **Content item auto-classification (M02)** — On every item entering the data bank: topic, category, keywords (min 5), sentiment, target audience, complexity level, evergreen score (1–10), show suitability score (0–100)
- **Trend composite scoring (M03)** — Daily virality (search volume + X engagement + news frequency) + relevance (public impact + educational value + national importance) + longevity (1-day / 1-week / evergreen) scoring for Top 10 Trends dashboard
- **Show brief generation assistance (M05)** — Draft the 5-question brief (why selected, why now, why important, what impact, what awareness) based on selected content item and format
- **Guest recommendation engine (M05)** — Match guest profiles from F4 master data to show topic; output shortlist with justification notes
- **Format selection assistance (M04)** — Recommend best show format based on content type, urgency, required depth, and target audience
- **Post-show performance insights (M13)** — AI narrative summarising show performance for the weekly review meeting; flag format/topic/guest patterns

### F6 call pattern for this app

Prompt IDs follow the convention `sip.<feature>_v<n>`. Define them in `apps/sip/foundation/f6-ai-service/prompts/`.

```python
from platform.ai import ai_call

response = await ai_call(
    prompt_id="sip.<feature_name>_v1",
    inputs={
        # pass UUIDs and codes, NOT names/phones/Aadhaar
        # F6 redacts PII as a safety net but YOU are the primary defence
    },
    priority="normal",  # or "high" for user-facing real-time, "low" for batch jobs
    correlation_id=request_id,
)

# Validate output against your expected schema before using it
```

### Cost awareness for this app

Monthly F6 budget for `SIP` is set during planning. F6 emits warnings at 80% spend; non-critical calls (`priority="low"`) start failing at 100%. M02 auto-classification runs on every ingested item — embed-based pre-filter before expensive LLM classification to control cost. Watch the F6 admin UI during the first month and tune.

### What NOT to use AI for in this app

- Anything deterministic (checklist validation, approval stage routing, publish scheduling rules)
- Anything where a single wrong answer is unacceptable
- Anything where a database query is faster and more reliable

## 7. Integrations

### Cross-app integrations

SIP is self-contained and does not integrate with other Politikos apps at runtime. Published content and analytics data are available for platform-level reporting if required in a future phase.

### External integrations

- **Intelligence sources**: X (Twitter) API, NewsAPI, GNews, RSS feeds (national + regional outlets), PIB and state government portals, YouTube channels, research portals
- **Analytics ingestion**: YouTube Data API, Meta Graph API (Instagram + Facebook), X API v2, LinkedIn Content Analytics API, Spotify Podcast Analytics
- **Notification delivery**: email (SES), WhatsApp Business API (MSG91), SMS (DLT-registered)
- **Workflow engine**: Temporal (F7) for show approval and broadcast approval state machines

## 8. Sprint plan

This app spans **9 sprints** with **72 tickets** (478 story points, 6 AI). Full ticket detail in `docs/Sprint_21_*.docx` or in the master `docs/Politikos_Sprint_Plan_and_Tickets.xlsx` filtered by `SIP`.

| Sprint | Weeks | Theme | Tickets | Points | AI |
|--------|-------|-------|---------|--------|-----|
| S1 | 1-2 | Foundation setup + app skeleton | 7 | 31 | — |
| S2 | 3-4 | Intelligence collection + data bank (M01, M02) | 9 | 65 | 1 |
| S3 | 5-6 | Trend engine + format library (M03, M04) | 8 | 47 | 2 |
| S4 | 7-8 | Show brief builder + approval workflow (M05, M06) | 8 | 61 | 2 |
| S5 | 9-10 | Pre-production management (M07) | 8 | 57 | — |
| S6 | 11-12 | Production + post-production (M08, M09) | 7 | 47 | — |
| S7 | 13-14 | Broadcast approval + publishing engine (M10, M11) | 7 | 58 | — |
| S8 | 15-16 | Posting decision + performance analytics (M12, M13) | 8 | 54 | 1 |
| S9 | 17-20 | Training/SOPs + integration QA + UAT (M14) | 10 | 58 | — |

## 9. First tasks to implement

If you're starting fresh on this app, these are the right opening moves. Each is a real ticket from the sprint plan; the suggested prompt is what to give Claude Code first.

### 1. POL-SIP-004

Try this Claude Code prompt:

> POL-SIP-004 — Scaffold the FastAPI skeleton with the `sip` Postgres schema, Keycloak OIDC integration (F1), audit log write via F5, and OpenTelemetry setup via F9. Match the patterns in `apps/emp/backend/`.

### 2. POL-SIP-008

Try this Claude Code prompt:

> POL-SIP-008 — IntelligenceSource registry: data model, CRUD API, source type enum (X/RSS/NewsAPI/YouTube/manual). Then POL-SIP-009 — X API adapter and POL-SIP-010 — RSS/NewsAPI adapter. Wire all three into the ContentItem ingest pipeline.

### 3. POL-SIP-013

Try this Claude Code prompt:

> POL-SIP-013 — AI auto-classification via F6. Define the prompt `sip.content_classify_v1` with input schema (content body, source type, keywords) and output schema (category, sentiment, relevance score). Write the service call, the endpoint, and the accuracy audit test.

Full ticket list with descriptions, estimates, and branch names: see `docs/Sprint_21_Show_Intelligence_Platform.docx`.

## 10. App-specific gotchas

- The 3-stage show approval (M06) and 3-gate broadcast approval (M10) are **sequential and mandatory** — no stage can be skipped, no gate can be bypassed. Enforce at the API level, not just the UI.
- M01 cost scales with source count and frequency. Start with 20 sources, review after 2 weeks, add more only when ingestion pipeline is proven stable.
- M02 auto-classification cost: use embedding-based pre-filter (cheap) before LLM classification (expensive). Never call F6 on every raw item — cluster first, classify representatives.
- M07 script pipeline has 7 draft versions. Version history is mandatory (legal requirement for published content). Never overwrite; always append a new version with author + timestamp.
- Equipment double-booking (M08) is unforgivable during a live shoot. Conflict detection runs on every booking save — not just on submit.
- Broadcast approval gate order is fixed: Legal → Editorial → Management. Legal must clear before Editorial finalises; both must clear before Management signs. Do not allow parallel gate completion.
- Analytics ingestion (M13) from social platform APIs can lag by hours. Always display metrics with an explicit "as of [timestamp]" label — never imply real-time.
- SOPs (M14) are versioned. A published SOP is immutable — create a new version, never edit the live one.

## 11. DPDP considerations

This app handles personal data of guests and crew members under the **DPDP Act 2023**. See root CLAUDE.md §17 for the baseline; app-specific requirements:

- Guest profiles contain name, contact, social presence — accessible only to `guest_manager`, `executive_producer`, and `content_lead`
- Guest consent forms (captured in M07) must be stored in F3 and referenced in F5 audit before any appearance is confirmed
- Crew personal data (contact, availability) retained only for active production; archived after show is published
- No guest PII passed to F6 AI — pass guest_id (UUID) only; F6 applies PII redaction as a safety net
- Video recordings of guests: explicit consent scope (broadcast + social clips) captured before shoot; no reuse outside scope

Every PR that touches personal data in this app must satisfy the DPDP checklist in the root CLAUDE.md.

## 12. Telugu / i18n requirements

This app is bilingual (Telugu + English). See root CLAUDE.md §18 for the global setup.

- **English is the default**, Telugu is the alternate (internal production team may prefer either).
- All user-facing strings extracted to `messages/en.json` and `messages/te.json` from day 1.
- Show briefs, SOP documents, and training materials should support both languages — authors select language at creation time.
- Test Telugu rendering on actual Android Chrome and iOS Safari with the Noto Sans Telugu UI font.
- Dates/numbers via `Intl.DateTimeFormat("te-IN")` and `Intl.NumberFormat("te-IN")`.
- Publishing captions (M11) and social media posts are authored per-language as separate fields — not auto-translated.

## 13. References

- **Full spec**: `docs/App_21_Show_Intelligence_Platform.docx`
- **Sprint plan**: `docs/Sprint_21_Show_Intelligence_Platform.docx`
- **All tickets**: `docs/Politikos_Sprint_Plan_and_Tickets.xlsx` — filter "All Tickets" by App = `#21` or code `SIP`
- **Sprint conventions**: `docs/Politikos_Sprint_Conventions.docx`
- **Portfolio plan**: `docs/Politikos_Portfolio_Plan_v1.2.docx`
- **Root CLAUDE.md**: `/CLAUDE.md`

---

**Document version**: 1.0
