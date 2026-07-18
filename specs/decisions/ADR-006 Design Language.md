---
tags: [decision, design]
status: accepted
date: 2026-07-17
---

# ADR-006: Design language — "the auditor's highlighter"

## Context

The webapp shipped with a generic system-ui theme. As a SaaS product it needs a
visual identity, plus a real home page ([[Webapp]]). The identity should come
from the product's own world, not a template.

## Decision

CloudBill's world is the *audited bill*: ledgers, statements, tabular figures —
and the highlighter an accountant drags across the suspicious line. That last
gesture is literally what the product does, so it becomes the signature.

- **Palette**: cool paper `#F3F4F1` + blue-black ink `#16232E`; the one loud
  element is the highlighter yellow `#F5E663` (`.hl` swipe) reserved for
  anomalous figures and key phrases. Interactive accent reuses chart slot-1
  blue; debit red for negative deltas. Dark mode derives from the same roles.
- **Type**: Bricolage Grotesque (display), Instrument Sans (body),
  Spline Sans Mono for *all figures* (tabular numerals) — numbers are the
  protagonist of a billing product.
- **App shell**: ink-colored sidebar "spine" with a highlighter tick on the
  active page; content on paper; chart panels keep the validated dataviz
  surfaces (`#FCFCFB` / `#1A1A19`) so the chart palette stays contrast-safe.
- **Home page** at `/`: hero is a mock *daily statement* whose anomalous line
  gets swiped by the highlighter on load (the product's value in one gesture);
  dashboard moved to `/dashboard`. One orchestrated motion moment; everything
  else static; `prefers-reduced-motion` disables it.

## Reasons

- Deliberately avoids the current AI-design defaults (cream+serif editorial,
  black+acid accent, broadsheet hairlines) — the paper is cool-toned, the type
  is grotesque+mono, and the boldness budget is spent on a single
  subject-derived mark.
- The highlighter doubles as functional encoding: anomaly cells in every table
  use the same `.hl` treatment, so the brand mark *is* the data mark.

## Consequences

- Fonts load from Google Fonts CDN (consistent with [[ADR-002 No-Build Frontend]];
  self-host later if privacy requires).
- Highlighter yellow is close to the status-warning family; status colors keep
  icon+label pairing so hue never carries meaning alone.
