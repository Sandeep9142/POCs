# Technology Value Control Tower

Phase 1 provides an offline synthetic portfolio, reproducible validation and a design for later phases. No servers, databases, agents, connectors, models, executable approvals or ledger processing are present.

**All records are synthetic.** Recognizable vendor and product names are used for demonstration. People, roles, agreements, pricing, product fit, validation status, risks, incidents, decisions and benefits are invented. Nothing in these fixtures describes real vendor performance or actual commercial terms. No confidential enterprise data was used.

## Start with the data

- [CSV inventory, counts, findings and gaps](docs/phase-1-report.md)
- [Column dictionary, primary and foreign keys, examples and use-case matrix](docs/data_dictionary/catalogue.md)
- [Worked rules and scenario expectations](docs/business_rules/fixtures.md)
- [CSV checks](data/csv_validation_report.json) and [full fixture checks](data/validation_report.json)

Use Python 3.11 or later from this folder. The default cutoff is 2026-12-24 and seed is 4217. CSV work needs only the standard library. Generation overwrites the corresponding generated files. Keep edits to the source scripts if changes should persist.

```powershell
python scripts/generate_data.py
python scripts/validate_data.py --csv-only
```

To validate the supplied files without rebuilding, run only the second command. Exit code 1 means failure. The report records checks, counts, errors, expected review flags and totals. The validator also compares the data to the configured release. Intentional schema or scenario changes must update the generator, validation expectations and documentation together.

### Alternative reference dates

The scripts read exported environment variables. The .env.example file documents the defaults, with future settings reserved. It is not loaded automatically. For example, in a new PowerShell session set both values before generating and validating.

```powershell
$env:TVO_REFERENCE_DATE = "2028-02-29"
$env:TVO_SEED = "8102"
```

Use the same settings throughout a run. Return to the defaults by starting a fresh shell or setting the original values. Month ends refer to the last fully completed calendar month. The date moves the fixture calendar and the seed varies observations around fixed business cases. The checked-in examples use the default values.

### Rebuild the entire Phase 1 fixture set

The existing linked PDFs and golden expectations should be regenerated after changing the date or underlying commercial data. These commands use a local environment on Windows. On macOS or Linux use .venv/bin/python for its interpreter.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/generate_data.py
.\.venv\Scripts\python.exe scripts/generate_contracts.py
.\.venv\Scripts\python.exe scripts/generate_golden_cases.py
.\.venv\Scripts\python.exe scripts/validate_data.py --csv-only
.\.venv\Scripts\python.exe scripts/validate_data.py
```

No enterprise access, API keys or service dependencies are needed. ReportLab and pypdf are required only for PDF generation and full validation. The full report checks the data, PDF text and fixture references. It does not evaluate any model or workflow.

## Design index

- [Platform, four services, proposed APIs, integration and technology by phase](docs/architecture/platform.md)
- [Four stores, entity relationships, audit design and value_position](docs/architecture/persistence.md)
- [Seven agents, routing, approvals, security, MCP, ledger and evaluation](docs/architecture/workflows.md)

The diagrams use Mermaid. The current design is based on the supplied briefs and architecture pack v2 page 1. The remaining pages and blueprint were unavailable. Review the open decisions in the completion report before Phase 2.
