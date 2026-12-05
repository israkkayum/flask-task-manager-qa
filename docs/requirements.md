# Requirements and test oracles

Application: Flask Task Manager, BinaryNectar/task-manager, commit
`83d90a8b6bf970a93028e56f1dbe66926bbbeab0`.
Repository: https://github.com/BinaryNectar/task-manager

The supplied course brief defines the QA deliverables, not this application's behavior.
Application expectations below come from the pinned README, source, or explicitly stated QA assumptions.
No authentication exists in this application. No accounts, passwords, or remote API keys are needed.

| ID | Requirement / oracle | Basis |
| --- | --- | --- |
| R-LIFECYCLE | Create, list, read, edit, and delete tasks. Create returns 201, successful reads/updates 200, delete 204, missing ID 404. | README endpoint table; routes.py |
| R-COMPLETION | Completion is boolean, defaults false, and can be toggled both ways. | README, routes.py, services.py |
| R-DEADLINE | Optional deadline accepts YYYY-MM-DD and rejects impossible dates with 400. | README and routes.format_date |
| R-DEADLINE-UI | Users can enter a deadline through the browser form. | README Features, Project Structure and Web UI Usage explicitly promise deadline controls. |
| R-DATA | Changes persist in SQLite and are consistent across API, browser, and independent SQL reads. | README persistence statement and course integration requirement |
| R-VALIDATION | Missing required title and malformed JSON are rejected without creating records. Browser required/trim behavior blocks blank submissions. | routes.py and static/index.html |
| R-ACCESS | A selected workflow can be completed using the keyboard. | QA acceptance criterion, informed by WCAG keyboard guidance |
| R-COMPAT | The same create/complete/reload workflow functions in Chromium at 1280x800 and 390x844 without horizontal overflow or uncaught page errors. | QA-defined compatibility target, not an upstream support promise |
| A-01 | A required title must be a non-null, nonblank string. Empty/null titles should return 400. | Explicit assumption: UI requires and trims title; API should enforce the same meaningful-input rule. No maximum length is invented. |
| A-02 | Wrong-type input and non-object JSON should return a controlled client validation error, selected as 400. | Explicit assumption: documented API fields have types; malformed client input should not crash a service. |
| A-03 | Explicit null on PUT clears an optional deadline; omission preserves it. | Proposed API usability contract. README does not specify clearing semantics, so this finding is provisional pending maintainer confirmation. |
| A-04 | The icon-only Add button has a meaningful programmatic name describing its action. | Selected WCAG 4.1.2 Name, Role, Value criterion: https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html |

Unspecified maximum title length, past-date policy, user permissions, and production performance targets are not invented as requirements.
Flask's stock HTML error responses are recorded as actual behavior; JSON error bodies are a recommendation rather than an asserted published contract.

## Source references

- https://github.com/BinaryNectar/task-manager/blob/83d90a8b6bf970a93028e56f1dbe66926bbbeab0/README.md
- https://github.com/BinaryNectar/task-manager/blob/83d90a8b6bf970a93028e56f1dbe66926bbbeab0/routes.py
- https://github.com/BinaryNectar/task-manager/blob/83d90a8b6bf970a93028e56f1dbe66926bbbeab0/services.py
- https://github.com/BinaryNectar/task-manager/blob/83d90a8b6bf970a93028e56f1dbe66926bbbeab0/static/index.html
- https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html

## Attribution

The application is third-party work by BinaryNectar and its contributors. Its README declares MIT licensing; this QA archive does not redistribute the application repository. Bootstrap 5.3.0, Bootstrap Icons 1.10.5 and their font assets are cached unchanged from jsDelivr; see assets/manifest.json and THIRD_PARTY_NOTICES.md. Test code, analysis, and submission materials were prepared with Codex assistance. The student must review the work and follow the course's attribution policy. No student identity or execution evidence is fabricated.
