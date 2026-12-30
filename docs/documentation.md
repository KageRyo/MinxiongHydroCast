# 文件總覽 / Documentation

The README is the project overview. This index routes implementation, operations, data assets, and
governance details without duplicating changing deployment numbers.

想試用，可以從[快速開始](getting_started.md)跑一次合成資料示範。技術文件按用途列在下方。
公開網站提供文件與本機示範的操作步驟。[部署狀態](deployment_status.md)的數字都標有驗證日期。

- 操作服務：[API 與狀態判讀](api_reference.md)。
- 開發貢獻：[貢獻入口](contributing.md)與[文件站開發](site_development.md)。

## Understand the project

- [Project identity](project_identity.md): canonical name and package identifiers.
- [Project scope](project_scope.md): supported capabilities, non-goals, and geographic boundary.
- [Architecture](architecture.md): components, data paths, gates, and public/private boundaries.
- [Data source register](data_source_register.md): official authority, purpose, acceptance, and
  redistribution review.
- [Data contracts](data_contracts.md): persisted schemas, provenance, and validation behavior.
- [Storage layout](storage_layout.md): repository, runtime, data-root, and Git boundaries.
- [Data-root relocation](data_root_relocation.md): verified metadata migration after moving data
  assets.

## Operate the observation service

- [Operational use](operational_use.md): demo/live profiles, API, readiness, features, and
  production gates.
- [Single-host operations](single_host_operations.md): localhost-only systemd installation,
  monitoring, backup, and shadow evaluation.
- [Region profiles](region_profiles.md): reusable operational boundaries, coverage, and freshness.
- [Adapter development](adapter_development.md): public source interface and contract tests.
- [Deployment status](deployment_status.md): dated, public-safe rollout evidence.
- [Incident response](incident_response.md): detection, triage, containment, and evidence.
- [Rollback](rollback.md): application and data rollback procedure.

## Build data and model assets

- [Data assets](data_assets.md): durable external layout, build command, split, and
  checksum evidence.
- [v0.2 dataset protocol](v0.2_dataset_protocol.md): tracked manifests, synthetic checks, evidence
  gates, and redistribution boundaries.
- [Continuous event evidence](continuous_event_evidence.md): discovery, artifact completeness,
  human review, and formal-promotion boundary.
- [Event splits](event_splits.md): event-level leakage controls.
- [Radar data sources](radar_data_sources.md): official radar/QPE candidates and formats.
- [Radar tensor conversion](radar_tensor_conversion.md): grid and tensor contract.
- [Baseline results](baseline_results.md): smoke and formal independent-event metrics.
- [Optical-flow baseline](optical_flow_baseline.md): deterministic motion baseline, evaluation,
  and public-safe comparison report.
- [Model card](model_cards/minxiong_chiayi_baseline.md): intended use, evaluation, and limitations.
- [Model strategy](model_strategy.md): baseline-first model progression.

## Plan and govern

- [Tasks](tasks.md): current actionable work and acceptance checks.
- [Roadmap](roadmap.md): long-term milestones.
- [Completion plan](completion_plan.md): product-level exit criteria.
- [Decision authority](decision_authority.md): who may approve operational and data-model changes.
- [Security policy](https://github.com/KageRyo/MinxiongHydroCast/blob/main/SECURITY.md): vulnerability reporting and sensitive-data boundaries.
- [Changelog](https://github.com/KageRyo/MinxiongHydroCast/blob/main/CHANGELOG.md): released changes.

## Additional references

- [Radar source selection](radar_data_sources.md), [source adapters](radar_source_adapters.md),
  [event windows](radar_event_windows.md), and [spatial alignment](spatial_alignment.md).
- [WRA freshness evidence](wra_freshness_evidence.md) and [NowcastNet migration](nowcastnet_migration.md).
- [Release notes](releases/v0.1.13.md) and [migration notes](migration_notes.md).

## Release history

- [v0.1.0](releases/v0.1.0.md): observation service.
- [v0.1.1](releases/v0.1.1.md): portable reference implementation.
- [v0.1.2](releases/v0.1.2.md): deterministic optical-flow baseline.
- [v0.1.3](releases/v0.1.3.md): version metadata alignment.
- [v0.1.4](releases/v0.1.4.md): storage and deployment governance.
- [v0.1.5](releases/v0.1.5.md): data-root relocation.
- [v0.1.6](releases/v0.1.6.md): legacy documentation retirement.
- [v0.1.7](releases/v0.1.7.md): protocol archive tooling and source provenance.
- [v0.1.8](releases/v0.1.8.md): rolling backtests, offline replay and archive coverage.
- [v0.1.9](releases/v0.1.9.md): observation and research workbench refinement.
- [v0.1.10](releases/v0.1.10.md): protocol verification lock security update.
- [v0.1.11](releases/v0.1.11.md): rolling backtest manifests from event discovery.
- [v0.1.12](releases/v0.1.12.md): hash-locked installs and invalid JSON error details.
- [v0.1.13](releases/v0.1.13.md): CWA API key kept out of logs, New Year page times, safer snapshot locking.

`tasks.md` is the source of truth for current work; `roadmap.md` owns longer-term direction.
Runtime counts and gate metrics should be generated from run summaries, with only dated public-safe
snapshots recorded in `deployment_status.md`.
