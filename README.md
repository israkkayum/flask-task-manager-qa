# Flask Task Manager QA project

**Student** Israk Kayum Chowdhury (2638390650)  
**Application** [BinaryNectar Flask Task Manager](https://github.com/BinaryNectar/task-manager)  
**Tested commit** `83d90a8b6bf970a93028e56f1dbe66926bbbeab0`

The evaluation covers task creation, editing, completion, deletion, and deadline handling. The final run executed **48 cases** with **41 passed, 7 failed, and 0 blocked**. The seven failures support six findings, including one provisional finding.

| Review | Open |
| --- | --- |
| Test scope and strategy | [TestPlan.pdf](TestPlan.pdf) |
| Results, findings, and recommendations | [FinalReport.pdf](FinalReport.pdf) |
| Defect details and reproduction steps | [defect-register.xlsx](defect-register.xlsx) |
| Test cases and API responses | [Test case register](test-results/test-cases.csv) and [API register](test-results/api-register.csv) |
| Logs, screenshots, and browser traces | [Evidence index](evidence/README.md) and [final run](test-results/final-01/) |
| Requirements and assumptions | [Test oracles](docs/requirements.md) |

## Run on this Mac

Open `SQA_Project` in PyCharm. Select **Launch Task Manager** to start the app, or **Run All QA Tests** to run and record all six suites. The local configurations use the existing Python 3.11 environment. For a terminal run on this workspace, use `../.venv311/bin/python` in place of `python` in the commands below.

## Set up from an extracted ZIP

Use Python 3.11, Git, and Google Chrome. From the extracted project folder on macOS or Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/setup_application.py
python -m playwright install chromium
```

On Windows, create the environment with `py -3.11 -m venv .venv` and activate it in PowerShell with `.venv\Scripts\Activate.ps1`. On Linux, use `python -m playwright install --with-deps chromium` if browser system dependencies are missing.

Setup fetches and verifies the pinned source checkout. Selenium Manager finds a compatible ChromeDriver on the first Selenium run. You can point to an existing checkout with `SQA_APP_DIR`, or set `SQA_CHROME_BINARY` and `SQA_CHROMEDRIVER` for a specific Chrome installation. Browser assets in `assets/` are required by the local server. All test data is synthetic.

## Launch the app or run tests

```bash
python scripts/serve_application.py --database-dir .runtime/manual-demo --port 5055
```

Open [http://127.0.0.1:5055/](http://127.0.0.1:5055/). Stop the server with Ctrl+C.

```bash
python scripts/run_all.py
python -m pytest tests/unit -v
```

The full runner starts its own local servers, uses temporary databases, and writes a new directory under `test-results/`. The seven documented failures produce exit code `1` when they reproduce. The report and register refer to the submitted `final-01` run. The separate [reproduction record](test-results/reproduction-check.json) documents the rerun from an extracted archive and a fresh source checkout.

For an individual suite, pass `tests/api`, `tests/integration`, `tests/selenium`, `tests/playwright`, or `non_functional` to pytest. Use `python -m playwright show-trace <path-to-trace.zip>` to inspect a Playwright trace. [Third-party notices](THIRD_PARTY_NOTICES.md) describe the bundled assets.

## Presentation

Record your own 5–7 minute presentation, then enter the instructor-accessible URL in [presentation-link.txt](presentation-link.txt).
# flask-task-manager-qa
