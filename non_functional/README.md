# Non-functional protocol

Run `python -m pytest non_functional -v` after following the root README.
The full runner records these checks alongside the other suites.

| Check | Attribute | Method | Acceptance |
| --- | --- | --- | --- |
| NF-01 | Accessibility | Chromium keyboard Tab, Enter and Space through create/complete/delete | Correct focus destinations, no keyboard trap, correct final state |
| NF-02 | Accessibility | Playwright accessible-name assertion and ARIA snapshot of submit button | Meaningful action name, such as Add task |
| NF-03 | Compatibility | Chromium workflow at 1280x800 | Persistent completed task, no page errors or horizontal overflow |
| NF-04 | Compatibility | Chromium workflow at 390x844 | Same criteria as desktop |

Environment and actual results are in test-results/<run-id>/non_functional.
Screenshots and traces show the tested state. observations.json files capture measured browser version and method outcomes.

Limitations: these are four focused checks, not full WCAG conformance, a usability study, a screen-reader review, mobile coverage, or a performance/load test. NF-01 does not systematically assess visible focus or all dynamic focus transitions. NF-02 tests the Add button only. Compatibility covers one headless engine at two viewports. See docs/requirements.md for the oracle and assumptions.
