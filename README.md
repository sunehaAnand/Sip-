# Show Intelligence Platform (#21)

> **App code**: `SIP` · **Suite**: B — Media & Content Studio · **Phase**: TBD
> **Sprints**: 9 · **Tickets**: 72 · **Story points**: 478 · **AI tickets**: 6

## Quick start

1. **Read [`CLAUDE.md`](CLAUDE.md)** — full Claude Code context including data model, AI features, integrations, and starter prompts
2. **Review the spec**: [`docs/App_21_Show_Intelligence_Platform.docx`](docs/App_21_Show_Intelligence_Platform.docx)
3. **Review the sprint plan**: [`docs/Sprint_21_Show_Intelligence_Platform.docx`](docs/Sprint_21_Show_Intelligence_Platform.docx)
4. **Pick the first ticket** from the sprint plan — see suggested starters in `CLAUDE.md` §9
5. **Open Claude Code from this directory** — it loads `apps/sip/CLAUDE.md` and the root `/CLAUDE.md` automatically

## Sprint summary

| Sprint | Weeks | Theme |
|--------|-------|-------|
| S1 | 1-2 | Foundation setup + app skeleton |
| S2 | 3-4 | Intelligence collection + data bank (M01, M02) |
| S3 | 5-6 | Trend engine + format library (M03, M04) |
| S4 | 7-8 | Show brief builder + approval workflow (M05, M06) |
| S5 | 9-10 | Pre-production management (M07) |
| S6 | 11-12 | Production + post-production (M08, M09) |
| S7 | 13-14 | Broadcast approval + publishing engine (M10, M11) |
| S8 | 15-16 | Posting decision + performance analytics (M12, M13) |
| S9 | 17-20 | Training/SOPs + integration QA + UAT (M14) |

## Directory layout

```
apps/sip/
├── CLAUDE.md              ← Claude Code project memory (READ FIRST)
├── README.md              ← this file
├── docs/                  ← spec + sprint plan for this app
├── foundation/            ← SIP-owned F1–F9 (self-contained, not shared with other apps)
├── modules/               ← 14 pipeline module folders (m01 through m14)
├── backend/               ← scaffold FastAPI here (see CLAUDE.md §3)
├── frontend/              ← scaffold Next.js here
└── shared/                ← shared types (codegen from OpenAPI)
```

## References

- Root context: [`../../CLAUDE.md`](../../CLAUDE.md)
- Sprint conventions: [`../../docs/Politikos_Sprint_Conventions.docx`](../../docs/Politikos_Sprint_Conventions.docx)
- Portfolio plan: [`../../docs/Politikos_Portfolio_Plan_v1.2.docx`](../../docs/Politikos_Portfolio_Plan_v1.2.docx)
- Master tickets: [`../../docs/Politikos_Sprint_Plan_and_Tickets.xlsx`](../../docs/Politikos_Sprint_Plan_and_Tickets.xlsx) — filter "All Tickets" by code `SIP`
