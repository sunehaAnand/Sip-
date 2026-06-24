# Pre-Production Operations Runbook (M07)

> **Ticket**: POL-SIP-040 · **Suite**: B — Media & Content Studio · **App**: SIP (#21)
> Covers the M07 pre-production pipeline built in POL-SIP-033 through POL-SIP-039:
> research documents, the script state machine, guest profiles and question banks,
> crew planning, and the F2 notifications tying them together.
>
> **A note on the numbers in this document**: CLAUDE.md and the sprint tickets don't
> specify SLA turnaround times or an escalation chain — those are operational policy,
> not something derivable from the code. The targets below are reasonable starting
> defaults based on typical TV/content production practice. They are **not enforced
> by the system** (no automated SLA timers exist yet) — treat them as the team's
> working agreement until real production data says otherwise, and revise this
> document when they do.

---

## 1. Crew roles

`CrewAssignment.role` (POL-SIP-036) is one of:

| Role | Responsibility | Typically assigned by |
|---|---|---|
| `director` | Creative direction on set; final call on shot composition and pacing | `production_manager` |
| `producer` | Owns the shoot end-to-end: schedule, budget, crew/guest logistics | `production_manager` / `executive_producer` |
| `camera_operator` | Operates camera(s); follows director's shot list | `production_manager` |
| `audio_engineer` | Mic setup, levels, audio QC during the shoot | `production_manager` |
| `lighting_technician` | Lighting setup and adjustment during the shoot | `production_manager` |
| `editor` | Post-shoot edit handoff; not present for the live shoot itself | `production_manager` |
| `production_assistant` | General floor support: timing, runners, guest greeting | `production_manager` |

**Booking mechanics** (POL-SIP-036): every booking has a `call_time` and `wrap_time`.
The system **rejects overlapping bookings for the same crew member** automatically —
`POST /show-briefs/{id}/crew` and `PATCH .../crew/{assignment_id}` both return `409
Conflict` if the requested window overlaps an existing booking for that person, on
*any* show. This is enforced at the API level; it cannot be bypassed by going around
the UI. A booking is also unconfirmed (`confirmed: false`) until the crew member is
explicitly marked confirmed via `PATCH .../crew/{assignment_id}` — see §3 for what
"confirmed" means operationally.

**Notifications** (POL-SIP-038): creating a booking automatically sends an alert to
`crew_member_contact` (email if it contains `@`, otherwise routed as a WhatsApp
number). This fires once, on creation — rescheduling (a `PATCH` that changes
`call_time`/`wrap_time`) does **not** currently re-notify. If you reschedule a crew
member, tell them directly until POL-SIP-038's scope is extended to cover updates.

**DPDP note** (CLAUDE.md §11): crew contact info is personal data, retained only for
the active production and archived after the show publishes. Don't paste crew contact
details into chat threads or external trackers — keep them in the system of record.

---

## 2. Script approval SLA

The script pipeline (POL-SIP-034) has 7 sequential stages. A script can only advance
one stage at a time, or be revised within its current stage — it cannot skip ahead or
move backward (enforced server-side, `409 Conflict` on violation). Once a script
reaches `locked`, it is immutable — no further versions can be created at all.

| Stage | Owner | Target turnaround | What "done" means |
|---|---|---|---|
| `outline` | `production_manager` / `executive_producer` | 1 business day from brief approval | Beat sheet / segment structure agreed |
| `draft1` | same | 1 business day from outline | Full first pass written |
| `draft2` | same | 1 business day from draft1 | Revisions from draft1 feedback incorporated |
| `review` | same, reviewed by `anchor` | 1 business day | Anchor has read through and flagged concerns |
| `approval` | `executive_producer` | 1 business day | Editorially signed off — no more content changes expected |
| `final` | same | same day as approval clears | Shoot-ready version; **fires an automatic notification** (POL-SIP-038) to `anchor` and `production_manager` |
| `locked` | same | immediately after the shoot, or before broadcast cut if no reshoot needed | Frozen for legal/audit purposes — CLAUDE.md §10 treats this as a legal requirement, not just a workflow nicety |

**Total target**: same-day-of-week turnaround across the 5 working stages
(outline → approval) is roughly **5 business days** end to end for a normal episode;
compress for breaking news at the team's discretion, but `review` should never be
skipped even under time pressure — that stage is `anchor`'s only checkpoint before
the script is treated as locked-in.

**Who can act on what**: only `production_manager` and `executive_producer` can
create or advance a script (no separate "scriptwriter" role exists in the system).
`anchor` has read-only access — they can pull the latest version and the full version
history (with diffs) via `GET .../scripts` and `GET .../scripts/latest`, but cannot
write. If an anchor needs a change, it goes through `production_manager`.

---

## 3. Escalation path

Escalate when a stage in §2 blows past its target turnaround, or when a crew/guest
booking can't be resolved through normal means.

1. **Script stage stuck** → `production_manager` (owns the script day to day) is the
   first escalation point. If `production_manager` is unresponsive or the blocker is
   editorial (not logistical), escalate to `executive_producer` — they own both the
   `editorial`/`approval` gate (POL-SIP-028) and `final`/general M07 pre-production.
2. **Crew booking conflict that can't be resolved** (the system will already reject
   the double-booking attempt with `409`) → `production_manager` reassigns or
   re-times the shoot. If no qualified crew member is available for the role at all,
   escalate to `executive_producer` to authorize a schedule change or external hire.
3. **Guest unresponsive to a confirmation request** (POL-SIP-038's
   `POST .../guests/{id}/request-confirmation`) → `guest_manager` (owns the guest
   relationship) attempts direct contact outside the system. If unresolved within
   24 hours of the original request, see the no-show playbook below — start
   identifying a backup guest in parallel rather than waiting until shoot day.
4. **Anything blocking `approval` or `final`** (the two stages right before a shoot)
   → escalate directly to `executive_producer` regardless of time of day; these are
   the two stages closest to broadcast risk per CLAUDE.md's M06/M10 gate philosophy.

There is no automated SLA-breach alerting in the system today — escalation is
currently a manual, judgment-based process. If repeated breaches become a pattern,
that's a signal to revisit this runbook (and possibly request a future ticket for
automated SLA tracking) rather than to keep escalating manually indefinitely.

---

## 4. Guest no-show playbook

This covers a guest who confirmed (via POL-SIP-038's confirmation-request flow or
direct contact) but doesn't show up, or cancels late, on shoot day.

1. **Don't wait past the scheduled call window.** If the guest hasn't arrived by their
   `call_time` plus a short grace period, `production_manager` calls the guest's
   contact on file (`GuestProfile.email` / `whatsapp_phone`, POL-SIP-038) directly —
   don't rely solely on the system notification having been seen.
2. **Notify the anchor and crew immediately**, even before a resolution is found —
   dead air on set is worse than a short delay announcement.
3. **Check the guest's question bank** (`GET /guests/{id}/questions`, POL-SIP-035) for
   any other guest already prepped on the same `core_topic` questions — a thematically
   adjacent guest from `GuestProfile` with `previous_appearances > 0` and matching
   `domain_expertise` is the fastest fallback, since they likely need less prep.
4. **If a same-day replacement guest is found**: the show brief, script, and crew
   bookings do **not** need to change — only the specific guest appearing changes.
   Update the guest's question bank for the new guest before the shoot resumes; don't
   try to retrofit the original guest's prepped questions onto a different person
   without review.
5. **If no replacement can be found in time**: escalate to `executive_producer` for a
   call on whether to reschedule the shoot entirely (crew bookings will need to be
   updated — re-check for conflicts via the normal booking flow, don't assume the
   existing crew windows still make sense) or proceed with a format change (e.g.,
   panel discussion → single-anchor commentary) for that episode.
6. **After the fact**: increment nothing automatically — `GuestProfile.previous_appearances`
   is informational and not auto-updated by a no-show or a completed appearance today.
   `guest_manager` should review the profile and, separately, flag the no-show in
   whatever channel the team uses for guest relationship notes (not currently a
   modeled field in `GuestProfile`).

---

## 5. Quick reference: endpoints used in this runbook

| Action | Endpoint |
|---|---|
| Book crew | `POST /show-briefs/{id}/crew` |
| Confirm crew | `PATCH /show-briefs/{id}/crew/{assignment_id}` (`{"confirmed": true}`) |
| Pull call sheet | `GET /show-briefs/{id}/crew/call-sheet` |
| Advance/revise script | `POST /show-briefs/{id}/scripts/advance` |
| View script history | `GET /show-briefs/{id}/scripts` |
| Request guest confirmation | `POST /show-briefs/{id}/guests/{guest_id}/request-confirmation` |
| View/manage guest question bank | `GET/POST/PATCH/DELETE /guests/{guest_id}/questions` |

All of the above write F5 audit log entries (actor, before/after, timestamp) —
if a dispute arises about who did what when, the audit log is the source of truth,
not memory or chat history.
