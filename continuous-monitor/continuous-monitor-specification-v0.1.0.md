# OpenCCMWatcher — Continuous monitor specification v0.1.0

| Property | Value |
| --- | --- |
| Date | 16 December 2026 |
| Status | Initial implementation specification — CityFibre demonstration |
| Workstream | Continuous passive monitoring (Linux/Python) |
| Operating mode | Discovery only |
| Data product | OCCMW-001, generic ODPS v0.5.0 |
| Operator behaviour profile | CityFibre v0.2.0 |
| Reference store | SQLite |

## 1. Purpose and scope

Build a minimal, independent open-source monitor that passively observes ONT-originated CCMs at a RISP observation point on one ENNI. The collector and state machine provide three current operational diagnostics: **ONT status, UNI/Router status and ENNI status**.

The v0.1.0 implementation is a limited reference example, not the full ODPS. It provides current observations and state, not historical data, temporal analytics or alarm history. On-demand router CLI diagnostics is a separate workstream sharing the same ODPS.

## 2. Architecture

```mermaid
flowchart TD
    A[Mirrored CityFibre CCM traffic] --> B[Python collector]
    P[Operator profile and deployment configuration] --> B
    P --> C[Python state machine]
    B -->|Latest observations and collector health| D[(SQLite)]
    D -->|Latest observations and health| C
    T[Periodic timer] --> C
    C -->|Current ONT, UNI and ENNI status| D
    D --> E[External consuming system / NMS]
```

Both producer functions publish to the same SQLite database. The state machine evaluates independently of continued packet arrival. Downstream consumers read the current state and manage their own historical storage, analytics and alarm policy. SQLite is a reference choice, not an ODPS requirement.

The NetMinded-specific translator, API compatibility layer, MNOC feed generator and HTTP status mapping are outside this open-source specification and must not be included in the public repository.

## 3. Deployment and operator configuration

| Setting | Initial value / behaviour |
| --- | --- |
| `operator_id` | cityfibre |
| `profile_id` | cityfibre-wholesale-ftth |
| `profile_version` | 0.2.0 |
| `observation_point_id` | Deployment-defined identifier |
| `enni_id` | Static deployment-defined ENNI identifier; one ENNI per capture deployment |
| `capture_interface` | Deployment-defined Linux interface receiving authorised mirrored traffic |
| `db_path` | Deployment-defined local SQLite path |
| `expected_meg_level` | 4 |
| `expected_mep_id` | 4, provisional profile baseline; configure rather than hard-code |
| `ccm_interval_seconds` | 10 |
| `continuity_timeout_multiplier` | 3.5 |
| `continuity_timeout_seconds` | 35, derived from interval × multiplier |
| `state_evaluation_period_seconds` | 1 second (proposed implementation default) |
| `collector_heartbeat_period_seconds` | 5 seconds (proposed implementation default) |
| `collector_heartbeat_timeout_seconds` | 15 seconds (proposed implementation default) |
| `state_heartbeat_timeout_seconds` | 60 seconds (generic ODPS stale-consumer limit) |
| `operating_mode` | discovery |
| `rdi_interpretation` | Asserted = no UNI link/device; cleared = UNI link present, provisional CityFibre interpretation |

The configuration implements the selected operator profile and retains the version for provenance. CityFibre cadence, MEP constraints, RDI semantics and name rules remain draft parameters pending operator validation. The effective timeout is not a CityFibre SLA.

## 4. Collector specification

### 4.1 Behaviour

1. Open the configured capture interface and observe traffic passively. Do not transmit OAM frames or retain customer payloads. Validate and decode ONT-originated Ethernet CFM/Y.1731 CCMs for the configured ENNI/observation context.
2. Extract the data attributes below; distinguish observed values from configured expectations. Reject malformed frames and keep out-of-scope frames from refreshing valid observations. For this first implementation, use the configured MEG level, provisional MEP ID and advertised CCM interval as eligibility filters. Flag/log (without customer payload or identifying details) a configuration discrepancy rather than silently changing the configured interval. The exact capture filter, protocols/encapsulation visibility and MEP scope must be checked against representative capture evidence.
3. Discover observed streams automatically. Resolve S-references only using supported CityFibre format rules. A valid in-scope CCM with an unrecognised MA name still provides ENNI reception evidence; do not invent a service identifier.
4. Upsert the latest eligible observation for each distinguishable stream. Never add a row for every frame. Maintain a capture-session identifier and collector heartbeat independently of CCM arrivals, including periods of silence.
5. On capture failure, report collector health as not working if possible. Start a new capture session on restart or recovery after an interruption; fresh observations from that session are required before reasserting ONT/UNI health.

### 4.2 Latest observation fields (`observations`)

| Field | Type | Meaning |
| --- | --- | --- |
| `stream_id` | TEXT (primary key) | Deterministic key derived from the scoped observed stream identity |
| `operator_id` | TEXT | Operator namespace |
| `profile_id` / `profile_version` | TEXT | Profile provenance |
| `observation_point_id` | TEXT | Actual point of observation |
| `enni_id` | TEXT | Configured ENNI association |
| `meg_name` | TEXT | Original decoded MA/MEG name |
| `meg_level` | INTEGER | Observed maintenance level |
| `mep_id` | INTEGER | Observed originating MEP ID |
| `source_mac` | TEXT | Source Ethernet MAC address from the received frame |
| `s_vlan` | INTEGER or NULL | Observed service VLAN when visible and role known |
| `c_vlan` | INTEGER or NULL | Observed customer VLAN when visible and role known |
| `ccm_interval_seconds` | REAL | Advertised interval, not a configured substitute |
| `rdi` | INTEGER 0/1 or NULL | Last observed RDI flag; NULL if unavailable |
| `service_reference` | TEXT or NULL | Candidate operator-local S-reference |
| `qualified_service_id` | TEXT or NULL | Operator-qualified ID only if mapping is validated |
| `service_reference_validation_state` | TEXT | validated / provisional / unresolved |
| `identifier_rule_id` / `identifier_rule_version` | TEXT or NULL | Applied parsing rule provenance |
| `last_ccm_received` | TEXT | Latest eligible CCM timestamp in UTC (RFC 3339) |
| `last_ccm_received_monotonic_ns` | INTEGER | Host monotonic clock at reception for elapsed-time calculation |
| `capture_session_id` | TEXT | Current capture session identifier |

Use operator, observation point, ENNI, observed VLAN pair (including explicit missing-tag indicators), MA name, MEG level and MEP ID in the stream key. Retain source MAC as an attribute rather than making an unvalidated S-reference or changing MAC the sole identifier. The first deployment assumes one transmitter per distinguishable key; report ambiguous/colliding identities as unverified and avoid silently combining unrelated services. If tags are stripped or not visible, preserve nulls; do not guess the VLAN role.

Initial supported MA name rule: CF-MEG-001 v1.0, full case-sensitive pattern `^([0-9]+)-CFH4$`; remove leading numeric zero padding, reject all-zero IDs, prefix uppercase S (synthetic example: `00012345-CFH4` → `S12345`). The mapping is an observed working baseline pending CityFibre validation. Unrecognised formats remain raw stream observations with an unresolved service reference; the alternative provisional format is deferred.

### 4.3 Collector health (`collector_health`)

One current record for the configured observation point/ENNI: `observation_point_id`, `enni_id`, `capture_session_id`, `capture_working` (0/1), `heartbeat_at` (UTC), `heartbeat_monotonic_ns`, `session_started_monotonic_ns`, and `health_reason`.

Working means the capture process is functioning, the interface/capture handle is operational and the capture loop has no known fatal error. Heartbeat updates must reflect the capture loop's health, not just an independent alive timer. Silence itself must not be interpreted as capture failure. A missing/stale heartbeat or known interface/capture failure yields unknown or unhealthy observation. This basic mechanism cannot prove an upstream traffic mirror is correctly delivering data.

## 5. State machine specification

### 5.1 State encoding

| Stored integer | Colour | Meaning |
| --- | --- | --- |
| 1 | Red | Negative operational assertion / alarm condition defined per diagnostic |
| 2 | Amber | Insufficient evidence or continuity not visible |
| 3 | Green | Positive operational assertion |

The state integers are part of the reference interface. Do not embed HTTP status codes or proprietary consuming-system logic in the public producer.

### 5.2 Eligibility and freshness

The evaluator uses the effective profile/configuration and latest eligible observations. For a live, healthy capture session, a CCM is fresh when elapsed time since reception is less than 35 seconds. At elapsed time greater than or equal to 35 seconds it expires. Use host monotonic elapsed time on the same Linux host and capture session; preserve UTC timestamps for external consumption. Never treat an observation from a previous capture session as current.

A current healthy capture session with no CCMs yet is given one full continuity timeout (35 seconds) from verified capture startup/recovery before declaring no ENNI CCM reception. An eligible CCM during that window confirms ENNI continuity immediately.

### 5.3 ONT status

| Condition | Status | Value |
| --- | --- | --- |
| Fresh eligible CCM from the ONT; observation operating | Green | 3 |
| Last eligible CCM has expired; observation operating | Amber | 2 |
| Observation unavailable/unhealthy, or no fresh evidence in current capture session | Amber | 2 |

Red is unused in v0.1.0. A powered-off ONT may be normal subscriber behaviour; missing CCMs are not proof of an FTTH fault. Preserve the underlying ODPS distinction between `confirmed`, `unconfirmed` and `unknown` in `continuity_state` and reason, although the alarm presentation maps the last two to Amber.

### 5.4 UNI / Router status

| ONT status | RDI evidence | UNI / Router status | Value |
| --- | --- | --- | --- |
| Green | Fresh RDI clear (0) | Green | 3 |
| Green | Fresh RDI set (1) | Red | 1 |
| Green | RDI missing, ambiguous or outside supported profile | Amber | 2 |
| Amber | Any retained RDI value | Amber | 2 |

The current inference must be invalidated in the same state publication as loss of ONT visibility. The last observed RDI flag remains available but does not establish current UNI state. On receipt of a fresh eligible CCM, reassess immediately from that CCM. RDI polarity/exclusivity requires CityFibre confirmation; this status describes the physical UNI link under the working interpretation, not router health, IP connectivity or the identity of a connected device.

### 5.5 ENNI status

Apply to the configured ENNI independently of individual ONT and UNI colour. Consider all eligible in-scope CCM reception, including streams whose MA name cannot yet be mapped to a verified S-reference.

| Condition | ENNI status | Value |
| --- | --- | --- |
| Collector working and at least one eligible CCM fresh in this ENNI's current capture session | Green | 3 |
| Collector working, no eligible CCM fresh, and at least 35 seconds since capture session startup/recovery | Red | 1 |
| Collector working, no eligible CCM yet, and within the initial 35-second observation window | Amber | 2 |
| Collector not working, health unknown or heartbeat stale | Amber | 2 |

No minimum discovered ONT count is required for this ENNI reception alarm. Once the timeout has elapsed with a working collector, absence of all CCMs is Red even when nothing was discovered. Fresh CCM reception immediately restores Green. UNI status does not affect ENNI status.

Red means **no visible eligible CCMs on this ENNI while the local collector is considered working**; it is not proof of an ENNI hardware/network fault, or proof that every service is down. Green establishes at least partial observed continuity, not complete ENNI health. This is a reference implementation alarm classification. The generic ODPS ENNI continuity assertion remains Unknown when there is no known expected service population; discovery-mode alarm Red does not assert that all provisioned services failed. Only known expected streams with reliable coverage support an Unconfirmed underlying ENNI assertion. The local capture-health limitation is particularly important when interpreting a Red ENNI.

### 5.6 Publication and consistency

Evaluate on a periodic 1-second timer independently of arrivals, using a consistent read of observations and collector health. Publish current ONT/UNI and ENNI outputs coherently in one transaction. Recompute UNI status even if no RDI update has arrived; when observation expires the published statuses must both be Amber. Publish evaluation timestamps and a heartbeat even while evidence remains unchanged. Consumers must treat stale/missing state heartbeat as unavailable (Amber), never continue treating an expired Green or Red row as current.

## 6. SQLite data model — first implementation

Four logical tables:

| Table | Writer | Key and purpose |
| --- | --- | --- |
| `observations` | Collector | `stream_id` — latest eligible CCM observation and identity per stream |
| `collector_health` | Collector | Observation point + ENNI — capture session and current process health |
| `current_state` | State machine | `stream_id` — current ONT and UNI state |
| `enni_state` | State machine | Observation point + ENNI — current collective reception alarm and underlying assertion |

Use integer state values constrained to 1, 2, 3; ONT status accepts 2 or 3 only in this release. Use SQLite transactions, WAL mode and a bounded busy timeout for concurrent collector/state-machine access. Each logical record represents current data only and is updated in place (UPSERT). No state-transition/event tables, historical observations or historical queries are required.

### 6.1 Current ONT/UNI state fields (`current_state`)

| Field | Type |
| --- | --- |
| `stream_id` | TEXT, primary key |
| `enni_id`, `observation_point_id`, `capture_session_id` | TEXT |
| `service_reference`, `qualified_service_id` | TEXT or NULL |
| `service_reference_validation_state` | TEXT |
| `ont_status` | INTEGER (2 or 3) |
| `continuity_state` | TEXT (confirmed / unconfirmed / unknown) |
| `ont_status_reason` | TEXT |
| `uni_status` | INTEGER (1, 2 or 3) |
| `uni_status_reason` | TEXT |
| `last_ccm_received` | TEXT or NULL, exact evidence timestamp used for evaluation |
| `evaluated_at` / `published_at` | TEXT (UTC) |
| `observation_quality_state` | TEXT (working / unknown / failed, scoped to local collector checks) |
| `profile_id` / `profile_version` | TEXT |

Suggested reason codes: `ccm_fresh`, `ccm_timeout`, `no_current_session_evidence`, `collector_unhealthy`, `rdi_clear`, `rdi_set`, `rdi_unknown`, `continuity_unavailable`.

### 6.2 Current ENNI state fields (`enni_state`)

| Field | Type |
| --- | --- |
| `observation_point_id`, `enni_id` | TEXT, composite primary key |
| `capture_session_id` | TEXT |
| `enni_status` | INTEGER (1, 2 or 3) |
| `enni_status_reason` | TEXT |
| `enni_continuity_state` | TEXT (confirmed / unconfirmed / unknown; generic ODPS evidence semantics) |
| `last_ccm_received` | TEXT or NULL, latest eligible CCM on ENNI used for evaluation |
| `discovered_stream_count` | INTEGER, current session population |
| `fresh_stream_count` | INTEGER, current session fresh observations |
| `observation_quality_state` | TEXT (working / unknown / failed) |
| `evaluated_at` / `published_at` | TEXT (UTC) |
| `profile_id` / `profile_version` | TEXT |

Suggested reason codes: `ccm_present`, `no_ccm_within_timeout`, `startup_observation_window`, `collector_unhealthy`. To evaluate startup time, record the monotonic session start with the collector health record. Keep old last-observed values distinguishable from current evidence; after a collector restart, previously discovered streams become Amber until re-observed, and ENNI aggregation only uses observations from the new capture session.

## 7. Minimum acceptance scenarios

Synthetic test data or authorised test capture only. Use a healthy collector unless specified.

| Scenario | ONT | UNI | ENNI |
| --- | --- | --- | --- |
| Startup, no CCM, before timeout | No discovered ONT | No discovered UNI | 2 |
| Startup, no CCM, at/after 35 s | No discovered ONT | No discovered UNI | 1 |
| First eligible CCM with RDI clear | 3 | 3 | 3 |
| Eligible CCM with RDI set | 3 | 1 | 3 |
| RDI clear again on fresh CCM | 3 | 3 | 3 |
| One ONT CCM expires while another remains fresh | 2 (expired ONT) | 2 (expired ONT) | 3 |
| All fresh CCMs expire (including single-stream deployment) | 2 | 2 | 1 |
| Fresh eligible CCM resumes with RDI set | 3 | 1 | 3 |
| Capture failure or heartbeat becomes stale | 2 | 2 | 2 |
| Capture recovers, no current-session CCM yet, before timeout | 2 (previously discovered) | 2 | 2 |
| Unrecognised but eligible MA on configured ENNI, fresh CCM | Raw stream only; no verified service join | Profile-dependent on eligible RDI | 3 |

Additionally test timeout boundary at 34.999/35 seconds, ineligible frames not refreshing evidence, stale state heartbeat, database concurrency and prevention of invalid UNI Red/Green while ONT Amber.

## 8. Deferred capabilities / roadmap

The first release deliberately excludes:
- CCM inter-arrival gap/missed-interval inference and a potential Red ONT impairment condition.
- Provisioned (non-discovery) inventory, expected-but-never-observed ONTs and misconfigured MA-name checks.
- Advanced capture/mirroring health analysis, multiple ENNIs per capture instance and more complex service/stream collision handling.
- Additional operator profiles and router-specific on-demand CLI procedures (separate collection workstream).
- Historical recording, state transitions, temporal analytics and NetMinded proprietary integrations (outside open-source producer scope, not planned public features).

The roadmap may contain individual Markdown enhancement proposals, including operational value, required data, state logic, dependencies and acceptance criteria.

## 9. Completion criteria

Demonstrate passive capture and service discovery, publication of the latest observed fields to SQLite, timer-driven ONT/UNI expiry, RDI-dependent UNI status and ENNI state through loss/recovery of CCM reception. Verify the consumer can read the current data product from SQLite without needing to implement CCM semantics. The test suite must demonstrate that an inactive capture/evaluator is not presented as a trustworthy network alarm.

Specification and configuration are a draft reference implementation plan; no code, conformance tests or operator approval are claimed by this document.
