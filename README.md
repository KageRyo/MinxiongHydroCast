# MinxiongHydroCast

[![CI](https://github.com/KageRyo/MinxiongHydroCast/actions/workflows/ci.yml/badge.svg)](https://github.com/KageRyo/MinxiongHydroCast/actions/workflows/ci.yml)
[![CodeQL](https://github.com/KageRyo/MinxiongHydroCast/actions/workflows/codeql.yml/badge.svg)](https://github.com/KageRyo/MinxiongHydroCast/actions/workflows/codeql.yml)
[![Release](https://img.shields.io/github/v/release/KageRyo/MinxiongHydroCast)](https://github.com/KageRyo/MinxiongHydroCast/releases)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.13-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/code%20license-MIT-green)](https://github.com/KageRyo/MinxiongHydroCast/blob/main/LICENSE)
[![Status](https://img.shields.io/badge/status-operational%20prototype-2f7d57)](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/project_scope.md)
[![Forecast](https://img.shields.io/badge/forecast%20publication-blocked-b42318)](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/operational_use.md#production-gates)

Official-source hydrometeorological observations and reproducible rainfall-nowcasting data and
model development for Minxiong, Taiwan.

[Project website and documentation](https://kageryo.github.io/MinxiongHydroCast/) ·
[Quick start](docs/getting_started.md) · [API reference](docs/api_reference.md) ·
[Documentation index](docs/documentation.md)

**Status: Operational Prototype / Data and Model Development.** The observation service is usable on a
localhost-only deployment. The [label-free radar dataset-building protocol](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/dataset-protocol-v0.2.0)
is published: future observed radar frames provide targets, and weather regimes remain unknown.
Forecast publication and automated risk notifications retain their existing acceptance gates.

![MinxiongHydroCast observation workbench showing synthetic data, curated measurements and a neutral unevaluated shadow state](docs/assets/screenshots/operator-dashboard.png)

_Local workbench with synthetic demonstration data. Common measurements appear first; full
records and source checks remain expandable. Demo readiness and forecast publication stay blocked._

## What problem does this solve?

Official rainfall, radar, warning, and flood-sensor feeds are useful but have different schemas,
cadences, failure modes, and retention windows. A downloader alone cannot answer whether a
snapshot is fresh, internally consistent, reproducible, or safe to expose.

MinxiongHydroCast turns those feeds into a fail-closed observation, data, and model system:

- strict Pydantic contracts, freshness checks, and cross-page WRA sensor joins;
- bounded retries and explicitly degraded fallbacks without hiding schema drift;
- immutable snapshots with SHA-256, source authority, dataset ID, fetch time, and adapter version;
- CLI, read-only API, health/readiness endpoints, Prometheus metrics, backup, and operator view;
- reproducible CWA radar datasets with source/frame provenance, fixed splits and observed-frame targets;
- Persistence and Tiny U-Net evaluation behind promotion gates that can block publication.


## Architecture

```mermaid
flowchart LR
    subgraph Official["Official sources"]
        CWA["CWA Open Data<br/>gauges · radar · QPE"]
        WRA["WRA Open Data<br/>warnings · flood sensors"]
    end

    CWA --> INGEST["Adapters<br/>bounded retries"]
    WRA --> INGEST
    FALLBACK["WRA page parser<br/>degraded diagnostics"] -. transport-only fallback .-> INGEST
    INGEST --> CONTRACTS["Strict contracts<br/>schema · freshness · joins"]
    CONTRACTS --> SNAPSHOTS["Immutable snapshots<br/>provenance · SHA-256"]
    SNAPSHOTS --> SERVICE["Read-only service<br/>API · health · readiness · metrics · UI"]
    CONTRACTS --> EVIDENCE["Radar event evidence<br/>source QA · checksums"]
    EVIDENCE --> DATASET["Reproducible event splits<br/>tensor archives"]
    DATASET --> MODELS["Persistence<br/>weighted Tiny U-Net"]
    MODELS --> GATES{"Model + label +<br/>shadow gates"}
    GATES -- pass --> FORECAST["Experimental forecast API"]
    GATES -- blocked --> CLOSED["Forecast unavailable"]
```

Schema drift, invalid units or timestamps, broken measurement/catalog joins, and unexpected empty
observation sets fail the attempt. The optional scraper fallback is limited to transport,
authentication, timeout, HTTP, or rate-limit failures and never satisfies readiness. See the
[architecture](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/architecture.md)
and [data contracts](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_contracts.md).
The fixed radar-building protocol requires no manual weather or flood annotations. The separate
curated candidate-review workflow and operational model/alert gates remain unchanged.

## Official data flow

| Product | Authority and dataset | Use | Repository behavior |
| --- | --- | --- | --- |
| Rain gauges | CWA [`O-A0002-001`](https://opendata.cwa.gov.tw/dataset/observation/O-A0002-001) | Chiayi rainfall observations | Strict schema and 30-minute freshness gate |
| Rainfall warnings | WRA OpenApiv3 `Rainfall/Warning` | Active Chiayi warning context | Authenticated API; validated `Data=[]` is healthy |
| Flood sensors | WRA IoW Open Data [142980](https://data.gov.tw/dataset/142980) + [142979](https://data.gov.tw/dataset/142979) | Measurement/catalog join | Bounded full-transaction retry and 90-minute freshness gate |
| Radar | CWA `O-A0059-001` | 10-to-60-minute model development | External event archives; checksummed fixed splits |
| QPE | CWA `O-B0045-001` | Radar/gauge validation evidence | External synchronized evidence; not committed |

API keys, official raw files, event evidence, model weights, live snapshots, CCTV, and host
configuration are not committed. The
[source register](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_source_register.md)
records
authority, acceptance, and redistribution questions.

## Dated verification evidence

Public-safe verification on **2026-07-29**:

| Layer | Maturity | Evidence |
| --- | --- | --- |
| Observation service | Operational Prototype | Latest live snapshot healthy: 80 CWA gauges, 150 WRA flood sensors, validated empty warning set |
| Reliability | Active | 1,150 rolling attempts; 99.39% success and 97.39% readiness |
| Shadow gate | Blocked | Maximum ready-data gap 50.98 minutes; no confirmed heavy-rain period |
| Radar dataset | Data pipeline | Five real CWA events: 2 train / 1 validation / 2 held-out local tests |
| Forecast API | Disabled | Tiny U-Net does not consistently beat Persistence on CSI and lead-time gates |

These are dated observations, not an availability promise. The current public-safe rollout record
is in
[deployment status](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/deployment_status.md).

The later **2026-09-12** WRA freshness investigation recorded an unchanged flood-sensor
observation timestamp from September 2 despite successful fetches. Readiness correctly failed
closed. See [WRA freshness evidence](docs/wra_freshness_evidence.md). Neither the July verification
nor the September incident establishes today's private runtime state. The public documentation
site is static and does not connect to that runtime.

## Baseline results

The formal experiment uses six radar input frames to predict six target frames at 10-minute
cadence. Metrics below use independent validation/test events; lower RMSE and higher CSI are
better.

| Event | Split | Persistence RMSE | Tiny U-Net RMSE | Persistence CSI | Tiny U-Net CSI |
| --- | --- | ---: | ---: | ---: | ---: |
| Taiwan 2026-07-09 | validation | 9.654280 | **8.053179** | 0.188989 | **0.205842** |
| Minxiong/Chiayi 2026-07-03 | test | 10.421478 | **9.186911** | **0.315475** | 0.294527 |
| Minxiong/Chiayi 2026-07-11 | test | 9.154027 | **8.218313** | 0.119412 | **0.122282** |

The weighted Tiny U-Net lowers aggregate RMSE on all three events, but CSI regresses on one local
test event and some 10-to-60-minute lead-time gates regress. Therefore
`forecast_publication_ready=false`; Persistence remains the required benchmark. See the full
[baseline results](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/baseline_results.md),
[model card](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/model_cards/minxiong_chiayi_baseline.md),
and
[data assets](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_assets.md).

## Quick Start

Python 3.11 and 3.13 are tested in CI.

The fastest path is a credential-free, synthetic demo:

```bash
docker compose up --build
```

Open <http://127.0.0.1:8080/>. The dashboard shows demo rain gauges and flood sensors,
`/healthz`, intentionally blocked `/readyz`, Prometheus `/metrics`, and the forecast publication
gate. No API key or live official request is used.

If port 8080 is already in use, choose another host port:

```bash
MHC_DEMO_PORT=18080 docker compose up --build
```

![Synthetic Docker demo walkthrough: blocked readiness, demo observations, region coverage, and blocked forecast gate](https://raw.githubusercontent.com/KageRyo/MinxiongHydroCast/main/docs/assets/demo-walkthrough.gif)

_A 60-second capture of the credential-free synthetic stack. Every source is classified as
`demo_fixture`; readiness and forecast publication stay blocked._

For a local Python installation:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Create a deterministic demo snapshot without contacting live sources, then open the operator view:

```bash
mhc collect --region minxiong --mode demo --once
mhc serve --host 127.0.0.1 --port 8080
```

In another terminal:

```bash
curl --fail http://127.0.0.1:8080/healthz
```

Open <http://127.0.0.1:8080/>. Demo data intentionally does not pass readiness. Live collection
requires CWA/WRA credentials in an ignored `.env`; follow
[operational use](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/operational_use.md#run-the-observation-service)
rather than placing secrets
on the command line.

Useful entry points:

```bash
mhc --help
mhc collect --help
mhc serve --help
mhc dataset build --help
mhc data relocate-root --help
mhc event queue --help
mhc model evaluate --help
mhc model evaluate-optical-flow --help
mhc model optical-flow-report --help
mhc operations backup --help
```

The base wheel installs only Pydantic, Requests, and NumPy. Install capability extras only when
needed:

```bash
pip install "minxiong-hydrocast[scraper]"
pip install "minxiong-hydrocast[model]"
pip install "minxiong-hydrocast[report]"
```

## Example output

A live `/readyz` response can be reduced to the service contract with:

```bash
curl --silent http://127.0.0.1:8080/readyz |
  jq '{state, ready, latest_snapshot: {mode: .latest_snapshot.mode},
       latest_attempt: {status: .latest_attempt.status}}'
```

```json
{
  "state": "healthy",
  "ready": true,
  "latest_snapshot": {"mode": "live"},
  "latest_attempt": {"status": "ok"}
}
```

The service also exposes `/healthz`, `/metrics`, `/api/v1/status`, official observations,
region features, locations, shadow readiness, and a fail-closed experimental forecast endpoint.

## Evaluation and tests

```bash
python -m compileall -q src tests scripts
python -m ruff check .
python -m pytest -q
```

CI runs the same quality gates on Python 3.11 and 3.13. CodeQL, Dependabot, secret scanning, and
protected `main` rules provide repository-level controls. A separate clean-wheel job builds both
distributions, installs the wheel, verifies that `mhc` is the only executable, and exercises the
synthetic API/readiness/metrics/forecast-gate flow. Scheduled live-contract checks detect upstream
CWA/WRA changes without printing credentials.

## Limitations

- In a real flood, follow the official warnings. This is a prototype and isn't ready for public
  forecasts or emergency decisions.
- Five radar events do not cover enough typhoon, frontal, Mei-yu, and convective regimes.
- Radar reflectivity is not surface rainfall or flood depth; QPE/gauge validation is incomplete.
- Reviewed local flood labels have not reached the 10-positive / 20-negative minimum.
- The rolling shadow gate still lacks a confirmed heavy-rain period and has a gap above 30 minutes.
- Official data and trained-weight redistribution rights require separate review.
- The supplied deployment profile is localhost-only; public ingress requires authentication, TLS,
  ownership, incident response, and completed gates.

## Data, model, and code license

Repository code is released under the
[MIT License](https://github.com/KageRyo/MinxiongHydroCast/blob/main/LICENSE). That license does
not relicense CWA
or WRA data, third-party documents, event evidence, or trained weights. This repository ships
schemas and synthetic samples, not an official dataset or model checkpoint. Review the
[data source register](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_source_register.md)
and each authority's terms before
redistribution or commercial use.

## Roadmap and releases

Software and protocol artifacts have separate version lines. Install the software package for the
CLI/service; use the independent protocol release for the manifest, fixtures, exact source
inventory and dataset-building citation.

| Version | Milestone | State |
| --- | --- | --- |
| [`v0.1.13`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.13) | CWA API key kept out of logs, New Year page times, safer snapshot locking | Current software version |
| [`v0.1.12`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.12) | Hash-locked package installs and HTTP details for invalid JSON errors | Previous software release |
| [`v0.1.11`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.11) | Rolling backtest manifests from event discovery, plus Traditional Chinese documentation updates | Previous software release |
| [`v0.1.10`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.10) | Protocol verification lock security update | Previous software release |
| [`v0.1.9`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.9) | Observation and research workbench refinement, mobile replay and clearer verification states | Previous software release |
| [`v0.1.8`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.8) | Rolling backtests, offline event replay and archive coverage reports | Previous software release |
| [`v0.1.7`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.7) | Protocol archive tooling, strict QPE/gauge alignment, public documentation and source provenance | Previous software release |
| [`v0.1.6`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.6) | Complete retirement of AIWeatherForecast legacy documentation | Previous software release |
| [`v0.1.5`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.5) | Verified data-root relocation command and metadata integrity repair | Previous release |
| [`v0.1.0`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.0) | Observation Service | Previous release |
| [`v0.1.1`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.1) | One-command demo, lean package, region/adapter contracts, contributor entry | Previous release |
| [`v0.1.4`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.4) | Data-root migration, storage policy, and verified deployment metadata | Previous release |
| [`v0.1.3`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.3) | Version metadata alignment and release consistency | Previous release |
| [`v0.1.2`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/v0.1.2) | Deterministic optical-flow benchmark and public-safe comparison report | Previous release |
| [`dataset-protocol-v0.2.0`](https://github.com/KageRyo/MinxiongHydroCast/releases/tag/dataset-protocol-v0.2.0) | Label-free radar dataset-building protocol | Published 2026-10-20; source/frame provenance, fixed split, synthetic reconstruction and separate citation; no human annotations required |
| `v0.3.0` | Baseline Nowcasting | Planned; requires model, label, and lead-time gates |

### Research feature roadmap

All three research workflows are available since software v0.1.8. None requires manual weather
or flood annotations.

| Priority | Feature | Useful result |
| --- | --- | --- |
| 1 | [Rolling backtests](docs/rolling_backtests.md), [#58](https://github.com/KageRyo/MinxiongHydroCast/issues/58) | Available: persist Persistence/Optical Flow forecasts, score arriving radar targets, retain per-lead metrics and resume without changing saved predictions |
| 2 | [Offline event replay](docs/event_replay.md), [#59](https://github.com/KageRyo/MinxiongHydroCast/issues/59) | Available: replay stored radar and available QPE/gauges with source time, units, datum, missing data and model errors |
| 3 | [Archive coverage](docs/archive_coverage.md), [#60](https://github.com/KageRyo/MinxiongHydroCast/issues/60) | Available: summarize expected/captured/valid frames and source gaps, separating unavailable URLs from unknown retention |

Rolling backtests come first: they turn the current one-off event evaluations into repeatable
evidence as new observations arrive. Proposed research windows remain separate from the fixed
benchmark; normalization uses training data only. See the
[research workflows and next steps](docs/roadmap.md#label-free-research-workflows).

See [CHANGELOG.md](https://github.com/KageRyo/MinxiongHydroCast/blob/main/CHANGELOG.md), the
[v0.1.13 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.13.md),
[v0.1.12 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.12.md),
[v0.1.11 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.11.md),
[v0.1.10 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.10.md),
[v0.1.9 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.9.md),
[v0.1.8 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.8.md),
[v0.1.6 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.6.md),
[v0.1.5 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.5.md),
[v0.1.4 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.4.md),
[v0.1.3 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.3.md),
the [v0.1.2 release notes](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/releases/v0.1.2.md),
and the long-term
[roadmap](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/roadmap.md). Current work
belongs in [tasks](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/tasks.md); generated
deployment numbers do not belong in the README.

## Documentation

- Start here:
  [documentation index](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/index.md),
  [project scope](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/project_scope.md),
  [architecture](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/architecture.md)
- Operate:
  [operational use](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/operational_use.md),
  [single-host runbook](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/single_host_operations.md),
  [incident response](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/incident_response.md),
  [rollback](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/rollback.md)
- Contracts:
  [data contracts](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_contracts.md),
  [source register](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_source_register.md),
  [spatial alignment](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/spatial_alignment.md),
  [region profiles](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/region_profiles.md),
  [adapter development](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/adapter_development.md)
- Data and models:
  [dataset build](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_assets.md),
  [storage layout](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/storage_layout.md),
  [data-root relocation](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/data_root_relocation.md),
  [event evidence and review](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/continuous_event_evidence.md),
  [baseline results](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/baseline_results.md),
  [model card](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/model_cards/minxiong_chiayi_baseline.md)
- Governance:
  [decision authority](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/decision_authority.md),
  [security policy](https://github.com/KageRyo/MinxiongHydroCast/blob/main/SECURITY.md),
  [contributing](https://github.com/KageRyo/MinxiongHydroCast/blob/main/CONTRIBUTING.md),
  [roadmap](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/roadmap.md),
  [tasks](https://github.com/KageRyo/MinxiongHydroCast/blob/main/docs/tasks.md)
