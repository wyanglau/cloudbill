---
tags: [decision]
status: accepted
date: 2026-07-17
---

# ADR-003: AI model — claude-haiku-4-5 default, env-configurable, always fallback

## Context

The spec asked for `claude-3-5-haiku` for cost efficiency. That model was
**retired by Anthropic on 2026-02-19** — requests now return 404.

## Decision

Default to `claude-haiku-4-5` (the official replacement, $1/$5 per MTok),
overridable via `ANTHROPIC_MODEL`. Every AI feature must have a deterministic
non-AI fallback when `ANTHROPIC_API_KEY` is unset.

## Reasons

- Haiku-tier pricing fits the "cost efficiency" intent of the original choice.
- Env-configurable so a customer can pay for Sonnet/Opus quality if they want.
- Mandatory fallbacks keep [[Demo Mode]] and tests offline-safe and make AI an
  enhancement, not a dependency.

## Consequences

- Prompts constrain the model to provided context ("never invent numbers");
  quality of answers is bounded by the context builder, which is the place to
  invest next.
