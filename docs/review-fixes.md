# Review fixes and verification

The confirmed defects from the 2026-11-18 review are fixed:

- Registry discovery uses HTTPS; saved-query helpers validate destinations, send tokens in Authorization headers, reject redirects, and sanitize request errors. HTTP tests replace production mock branches.
- Package metadata declares runtime dependencies, plotting extras, and a build backend. Version discovery works during isolated builds. Vulnerable pins were upgraded.
- Disabled template constraints are omitted, chained filters retain their logic, and clones allocate independent constraint codes. Explicit codes are reserved so later filters cannot overwrite them.
- Lists accept streams, generators, and pathlib filenames. Empty text inputs raise ValueError before upload. Query uploads avoid unnecessary counts. Appending saved-list names and mixed list objects/names retains union semantics; transport failures are no longer retried as identifier uploads.
- Multiline JSON footers parse correctly, truncated responses fail, and long Basic-auth credentials produce valid headers. Authentication errors no longer include the client's token.
- Obsolete Python 2 names, duplicate definitions/imports, mutable defaults, swallowed errors, and mechanical lint/format findings were corrected.

## Validation

| Check | Result |
| --- | --- |
| `python setup.py test` on Python 3.12.16 | 164 passed, no skips |
| Ruff on library, packaging, and changed/new tests | Passed |
| Python 3.10 syntax compatibility | Passed for all 19 library/setup modules |
| Dependency audit of pinned requirements | No known vulnerabilities |
| Source distribution and wheel build | Passed |
| Wheel installation in an empty temporary environment | Dependencies installed automatically; imports, query construction, JSON parsing, and authentication-header smoke checks passed |
| Public HTTPS FlyMine registry discovery | HTTP 200 without redirect; returned an HTTPS service URL |
| `git diff --check` | Passed |

An independent review found additional explicit-code collision and pathlib append cases; regression tests reproduced both failures and passed after correction. No authenticated live-service requests or account mutations were performed. The complete live integration suite was not run.

## Aislop

Aislop 0.22.1 improved from **21/100 (Critical)** to **81/100 (Healthy)**. The final scan exits successfully with **0 errors, 22 warnings, and 0 fixable findings**. No rules, thresholds, exclusions, or baselines were changed.

The remaining warnings are:

- Seven module-size warnings: `constraints.py`, `lists/list.py`, `lists/listmanager.py`, `model.py`, `query.py`, `results.py`, and `webservice.py`. Splitting these public classes is a separate architectural refactor; these warnings remain unresolved.
- Thirteen print heuristics in documented display/registry functions and saved-query prompts. These are intentional user-facing output, not debug statements.
- Two URL heuristics: the canonical HTTPS registry endpoint and the project homepage in package metadata. These are intentional constants.

## Compatibility notes

Saved-query authentication and network failures now raise exceptions instead of returning error strings. HTTPS and redirect rejection are enforced for registry-backed helpers. Empty identifier inputs raise ValueError. Public method names, query/list operations, and documented display output are retained.

Raw execution logs and scan JSON are available in `/private/tmp/intermine-fixes-tests.log`, `/private/tmp/intermine-pip-audit-fixed.json`, `/private/tmp/intermine-aislop-fixed.json`, and `/private/tmp/intermine-package-final-build.log` for this workspace session.
