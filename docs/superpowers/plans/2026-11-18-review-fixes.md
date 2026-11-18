# Codebase Review Fixes Implementation Plan

**Goal:** Fix all confirmed review defects and actionable aislop findings, preserving the Python 3.10+ public API.

**Architecture:** Repair query serialization, secure registry and saved-query HTTP calls, normalize list inputs, and correct response parsing. Keep public modules and documented output APIs compatible. Update package metadata and vulnerable dependencies. Apply mechanical cleanup after behavior tests pass.

**Spec:** The review in `/private/tmp/intermine-codebase-review.md` and the user's instruction to fix all findings.

**Constraints:** Do not change aislop configuration or suppress rules. Keep pre-existing untracked user files. No publishing, commits, or remote account mutations are needed.

## Tasks

- [x] Query construction: add failing tests for disabled template parameters, mixed filter forms, and independent clones; fix `query.py` and supporting factory logic; run regression tests.
- [x] Secure saved queries: replace plaintext discovery and production mock branches, validate credential destinations, encode parameters, reject unsafe redirects, and exercise HTTP boundaries in tests.
- [x] Transport: test multiline success/error footers, truncation, long Unicode Basic credentials, and credential redaction; fix parsing and headers.
- [x] Lists: test streams, generators, empty content, and query uploads without counting; normalize content before validation and upload.
- [x] Packaging: declare runtime/build requirements, update affected pins, build a wheel in a temporary copy and import it in a fresh environment.
- [x] Quality: fix mechanical findings, mutable defaults and exception handling; retain genuine user output and explain heuristic false positives.
- [x] Verify: run the full unit suite, dependency audit, final aislop scan, and independent review of the combined diff.

## Review focus

Credential redirects must never forward tokens to an unvalidated destination. OR expressions must retain grouping when new filters are appended. Empty generators must not send uploads. Malformed/truncated responses must fail explicitly. Package installation must work without manually installing requirements.txt.

## Execution notes

The user authorized implementation. Query construction and saved-query HTTP work are delegated to separate agents with disjoint file ownership; the primary agent handles transport, lists, packaging, cleanup, and integration.

Independent review identified explicit constraint-code collisions and pathlib append compatibility; both were reproduced and fixed. Saved-list-name append behavior was preserved with tests. Final results and remaining nonmechanical warnings are documented in `docs/review-fixes.md`.
