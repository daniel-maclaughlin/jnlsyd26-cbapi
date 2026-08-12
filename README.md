# Jamf Compliance Benchmarks API Demo

A set of small, slide-friendly demo scripts for the **Jamf Platform API — Compliance Benchmarks (Beta)**. Every task is provided as a matched pair: a `zsh` version (`curl` + `jq`) and a Python version (`requests`). The scripts are intentionally short and light on error handling — they are teaching aids, not production tooling.

The demo is organised into three acts:

1. **Read** the current state of compliance benchmarks (scripts `01`–`06`)
2. **Create** a new benchmark from a baseline with customised rules (scripts `07`–`10`)
3. **Report** on benchmark results — passed / failed / unknown (scripts `11`–`13`)

> All scripts target the **Jamf Platform API** (`https://{region}.apigw.jamf.com`). Jamf Pro API is not used.

## Prerequisites

- A Jamf Platform API OAuth2 client (client ID + secret) with the `read:pro:compliance-benchmarks` privilege (and write privileges for the create script)
- **zsh scripts:** `curl` and [`jq`](https://jqlang.github.io/jq/) (`brew install jq`)
- **Python scripts:** Python 3.9+ and the packages in [`requirements.txt`](requirements.txt)

```bash
pip3 install -r requirements.txt
```

## Setup

Credentials are read only from a local `.env` file — nothing is hardcoded. Copy the example and fill in your values:

```bash
cp .env.example .env
```

```dotenv
JAMF_CLIENT_ID=your-client-id
JAMF_CLIENT_SECRET=your-client-secret
JAMF_REGION=us            # us | eu | apac
JAMF_TENANT_ID=your-tenant-id
```

`.env` is git-ignored and must never be committed. Only `.env.example` (with placeholder values) is tracked.

## Scripts

Each numbered task ships as both `NN_name.zsh` and `NN_name.py` with identical behaviour and output. Run either variant:

```bash
./02_list_benchmarks.zsh
python3 02_list_benchmarks.py
```

### Act 1 — Read

| # | Script | Arguments | Description |
|---|--------|-----------|-------------|
| 01 | `01_get_token` | — | Obtain an OAuth2 access token |
| 02 | `02_list_benchmarks` | — | List all compliance benchmarks |
| 03 | `03_get_benchmark` | `<benchmarkId>` | Summary of a single benchmark |
| 03 | `03_get_benchmark_json` | `<benchmarkId>` | Raw JSON of a single benchmark |
| 04 | `04_get_rule` | `<benchmarkId> [ruleId]` | Rule detail within a benchmark |
| 05 | `05_list_odv_rules` | `<benchmarkId>` | List rules with ODV (Organizational Defined Values) |
| 06 | `06_list_disabled_rules` | `<benchmarkId>` | List disabled rules |

### Act 2 — Create

| # | Script | Arguments | Description |
|---|--------|-----------|-------------|
| 07 | `07_list_baselines` | — | List available mSCP baselines |
| 08 | `08_list_baseline_rules` | `<baselineId> [osVersion] [odv]` | List a baseline's rules; optional macOS version filter and `odv` flag |
| 09 | `09_list_device_groups` | `[nameFilter]` | List device groups (optional name substring filter) |
| 10 | `10_create_benchmark` | `[title] [enforcement] [osVersion]` | Create a benchmark from `cis_lvl2` with rule customisations |

Script `10` reads [`overrides.json`](overrides.json) to apply rule customisations (ODV values and disabled rules) on top of the source baseline, so a single slide shows the data-driven diff. Defaults: title `JNL Demo Benchmark`, enforcement `MONITOR`, macOS version `26`.

macOS targeting is driven by which baseline `sources` branches are included — `26=tahoe, 15=sequoia, 14=sonoma, 13=ventura` — plus a client-side filter against each rule's `supportedOs`.

> **Note:** `10_create_benchmark` performs a live `POST` that deploys benchmark artifacts to devices. Review the payload before running it against a real tenant.

### Act 3 — Report

| # | Script | Arguments | Description |
|---|--------|-----------|-------------|
| 11 | `11_benchmark_report` | `[benchmarkId]` | Visual summary dashboard: overall gauge, per-section bars, worst-first rule table |
| 12 | `12_device_breakdown` | `[benchmarkId]` | Per-device list of failed rules |
| 13 | `13_full_matrix` | `[benchmarkId]` | Full rules × devices pass/fail/unknown matrix |

The reporting scripts default to a sample benchmark ID; pass a benchmark ID as the first argument to target your own. The Python variants use [`rich`](https://github.com/Textualize/rich) for colour tables and bars; the zsh variants use ANSI colour with `column`.

Enforcement modes: `MONITOR` (report only) or `MONITOR_AND_ENFORCE`.

## Security notes

- Credentials live only in `.env` and are never printed by the scripts
- `.env` is git-ignored; commit only `.env.example`
- These scripts favour brevity over robustness — add error handling and token caching before any production use

## License

Released under the [MIT License](LICENSE).
