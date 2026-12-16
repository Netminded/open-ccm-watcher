# OpenCCMWatcher — operator Y.1731 behaviour profile template

Companion specification for [OCCMW-001 — Passive Ethernet Service Continuity Data Product](OpenCCMWatcher-ODPS.md). This profile documents the expected behaviour of an operator network and the semantic parameters used to configure the collector and state machine; it is not a subscriber inventory, an executable configuration file, or an assertion about every service belonging to the operator.

## 1. Profile metadata and scope

| Property | Value |
| --- | --- |
| Operator name | TBD |
| Operator namespace (`operator_id`) | TBD |
| Profile ID (`profile_id`) | TBD — unique within operator namespace |
| Profile version | 0.2.0 |
| Status | Draft |
| Compatible generic ODPS | OCCMW-001 v0.5.0 |
| Profile owner / maintainer | TBD |
| Reviewer(s) | TBD |
| Last reviewed | TBD |
| Applicable service products, access technology and geography | TBD |
| Applicable ONT models / firmware / rollout cohorts | TBD |
| Evidence and source references | TBD |

Use one profile per materially different set of network behaviours; an operator may have multiple profiles. State whether values apply universally or only to an identified equipment/service cohort.

### Evidence status

For each expected value, record one of: **documented** (supported by operator documentation), **observed** (supported by specified capture or controlled observation; scope limited), **provisional** (hypothesis or candidate awaiting validation), **validated** (reviewed and tested within the stated scope), or **unknown** (no sufficient evidence). A profile may also explicitly mark fields not applicable. A documented or observed value is not automatically a validated mapping rule.

Record a source reference, capture/test date and applicable scope wherever possible. Do not use a missing field as a default. The generic ODPS determines the meaning of derived states and the distinction between observations and inferences.

## 2. Measurement context and topology

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Protocol and OAM message type | TBD | Unknown |
| Originating device and MEP direction/orientation | TBD | Unknown |
| Observation location (e.g. handover / ENNI, mirror, router) | TBD | Unknown |
| Observable direction(s) | TBD | Unknown |
| Service domain / maintenance domain boundaries | TBD | Unknown |
| ENNI, aggregation and service topology; relevant identifiers | TBD | Unknown |
| Redundant handovers, multi-homing or migration behaviour | TBD | Unknown |
| Service-to-ENNI mapping source and scope | TBD | Unknown |
| Expected OAM forwarding, filtering, termination or suppression | TBD | Unknown |

Describe the path from the originating MEP to each supported observation point. Document what the collector cannot see and when observation may become unreliable.

## 3. CCM and MEP behaviour

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| MEG / maintenance domain level(s) | TBD | Unknown |
| ONT-originating MEP ID(s) or allocation rule | TBD | Unknown |
| Other MEP IDs, directions and allowed multiplicity per service | TBD | Unknown |
| Advertised CCM interval(s), seconds | TBD | Unknown |
| Actual observed cadence, jitter and tolerance | TBD | Unknown |
| Destination MAC address(es) / EtherType / opcode and protocol version constraints | TBD | Unknown |
| Sequence number use, increment, wrap, restart and duplicate behaviour | TBD | Unknown |
| Recognised TLVs / Port Status or Interface Status, if present | TBD | Unknown |
| Behaviour during commissioning, suspension, ONT reboot and replacement | TBD | Unknown |
| Exceptions by equipment, firmware or service cohort | TBD | Unknown |

### State-machine configuration

| Configuration input / rule | Expected value / rule | Evidence status / source |
| --- | --- | --- |
| Expected CCM interval (seconds) | TBD | Unknown |
| Continuity timeout multiplier | 3.5 generic draft default; document any explicitly justified exception | Provisional |
| Derived continuity timeout (seconds) | Expected interval × multiplier | Derived; validate |
| Eligibility criteria and stream identity | TBD; applicable level, MEP, direction, context and other constraints | Unknown |
| Unexpected advertised interval | TBD; retain observed value separately from configured expectation | Unknown |
| Recovery | Fresh eligible CCM with reliable observation; generic ODPS rule | Proposed; validate |
| Dependent assertions / state rules | TBD; describe operator-specific interpretation, supporting stream, validity, applicability and invalidation | Unknown |
| Provisioned identity comparison | TBD; independent association key, comparison criteria and inventory validity rules | Unknown |

Use the operator profile/version to configure the collector and current-state evaluator, including cadence, elapsed-time expiry and dependent assertions. Derive the timeout rather than setting an inconsistent independent value. Specify explicit eligibility/tolerance rules for interval discrepancies; never silently substitute advertised interval for the configured expectation. Define which constraints establish a valid stream and which are informational diagnostics. Never change generic state semantics silently. A separately versioned machine-readable configuration may implement these parameters; label provisional values and record effective configuration. The generic ODPS requires time-driven state updates even when no new CCM arrives.

## 4. MA/MEG naming and service identity

Describe the MA/MEG name encoding (format, character set, length, padding, case, byte handling), expected conventions, uniqueness scope, and whether names identify services, equipment, or maintenance domains. Document whether an independently shared subscriber service identifier exists.

| Rule ID and version | Full-match pattern or decoding rule | Transformation | Example observed → derived (sanitised) | Validation status |
| --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | Unknown |

For each rule define invalid, no-match, ambiguous-match and provisional-match outcomes, as well as the identity equivalence used in provisioned-mode comparisons. Specify preservation of original name, rule and version, operator-local service reference and qualified ID. An unverified or provisional mapping must never be used as a confirmed inventory join.

Record whether the service reference persists across ONT replacement, service re-provisioning, ENNI migration, operator transfer and identifier reuse. Define the handling of multiple MEPs or MA/MEGs belonging to one service.

## 5. VLAN encapsulation and provisioning consistency

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Number of VLAN tags; supported untagged/single/dual/multiple-tagged cases | TBD | Unknown |
| Tag order and role (outer/inner, S-VLAN/C-VLAN) | TBD | Unknown |
| TPID(s), VLAN ranges/reserved values, PCP/DEI relevance | TBD | Unknown |
| Tag preservation, translation, stripping or insertion at observation point | TBD | Unknown |
| VLAN uniqueness scope (operator, ENNI, port or observation point) | TBD | Unknown |
| Expected relationship between MA/MEG identity, service reference and tag combination | TBD | Unknown |
| Provisioning inventory source, revision, freshness and lifecycle | TBD | Unknown |
| Multiple legitimate identities or encapsulations per service | TBD | Unknown |

Document an independent expected association key, including the operator namespace and applicable ENNI/observation context, plus the VLAN stack. In provisioned (non-discovery) mode, expected values are supplied by the deployment's current inventory, not inferred from this profile. Define whether exact MA/MEG name or a validated service identity equivalence is compared and how malformed or unrecognised names are handled. Preserve mismatching received identity; do not overwrite it with the expected identity or confirm continuity of the expected service on that evidence. A wrong received MA name must not by itself prevent independently locating the expected association.

In discovery mode, the collector has no expected subscriber inventory: report observed associations, but provisioning consistency is **not applicable**. In provisioned mode, evaluate comparison using fresh evidence within the independent association scope; a still-fresh unexpected identity can support a mismatch even when the expected stream's continuity is Unconfirmed. Expire stale evidence to Unknown; missing or stale inventory, unreliable observation or incomplete VLAN visibility also yield Unknown where reliable comparison is impossible. A mismatch supplies evidence of a potential inconsistency, not of cause or responsibility.

## 6. Source MAC addresses and equipment identity

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Expected source MAC derivation or relationship to ONT identity | TBD | Unknown |
| OUI / registered organisation or allocation prefixes | TBD | Unknown |
| Vendor, ONT models, hardware/firmware cohorts | TBD | Unknown |
| Expected MAC persistence across reboot, firmware upgrade, replacement and migration | TBD | Unknown |
| Multiple MACs, locally administered or virtual MACs | TBD | Unknown |

Record observed prefixes, lookup provenance and scope. An OUI is a vendor/registrant hint, not proof of a device manufacturer, model, or replacement. Unexpected prefixes should remain observations or conditional anomalies unless a validated operator rule supports stronger interpretation.

## 7. RDI and supplementary diagnostic interpretation

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| RDI set/clear conditions | TBD | Unknown |
| Relationship to UNI link, CPE connection, remote defect or other states | TBD | Unknown |
| Timing, persistence and vendor/firmware differences | TBD | Unknown |
| Relevant status TLVs and meaning | TBD | Unknown |
| Other operator-specific diagnostic hypotheses | TBD | Unknown |

Separate directly observed RDI flags and TLVs from their conditional interpretations. Record evidence required for each interpretation, counterexamples, polarity and conditions under which the inference is unavailable.

### Dependent current-state assertions

| Assertion | Applicable underlying stream / evidence | Values / interpretation | Invalidation and recovery |
| --- | --- | --- | --- |
| UNI connectivity, if supported | Confirmed current CCM continuity, reliable observation and RDI eligible under this profile | Define which RDI value/condition supports connected or disconnected | Unknown when continuity is Unconfirmed or Unknown, or evidence insufficient; Not applicable if assertion excluded; reassess with fresh eligible CCM |
| Other profile-specific assertion | TBD | TBD | TBD |

Do not expose connected/disconnected UNI states when associated CCM continuity is not Confirmed. Preserve last-observed RDI separately even after its validity expires. Define dependency and recovery rules and publish dependent states coherently with the underlying continuity state. For provisioned comparisons use the independent association/observation scope and freshness rules in section 5 rather than the expected identity's continuity alone.

## 8. Data quality, publication and operational constraints

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Minimum observation period / timeout test coverage | TBD | Unknown |
| Capture loss and health detection, clock accuracy and replay | TBD | Unknown |
| Mirroring/filtering constraints and VLAN visibility | TBD | Unknown |
| Duplicate capture/redundancy handling | TBD | Unknown |
| Inventory freshness / staleness rules | TBD | Unknown |
| Operational exceptions (maintenance, ceased services, migration) | TBD | Unknown |

Identify whether collection is on-demand or continuous. Apply generic ODPS freshness and current-state publication targets where supported. Document profile and inventory versions, observation, evaluation and publication timestamps and evidence provenance. The collector and state machine share a common data store providing latest observations and current state; SQLite is one possible reference implementation. Historical persistence, state-change history and other temporal analytics are the responsibility of downstream consumers, not an operator profile requirement.

## 9. Validation and acceptance

| Profile test | Evidence required | Status |
| --- | --- | --- |
| P01 — CCM parameters and direction | Representative captures across applicable cohorts | Open |
| P02 — MA/MEG mapping | Positive, negative and ambiguous examples reconciled with authorised inventory | Open |
| P03 — VLAN conventions and scope | Captures reconciled with handover/port context and provisioned inventory | Open |
| P04 — Timing and recovery | Expiry without new frames; recovery, interval discrepancies, capture/evaluator failure and stale heartbeat | Open |
| P05 — RDI and supplementary status | Controlled set/clear tests across cohorts; verify validity, expiry, dependency invalidation and recovery | Open |
| P06 — Source MAC / vendor | Prefix evidence and equipment comparison; replacement/migration cases | Open |
| P07 — Provisioning consistency | Match, wrong or unrecognised MA name, independent association, simultaneous conflicting identity, expiry, mismatch while expected continuity is Unconfirmed, VLAN-scope collision, discovery-mode non-applicability | Open |
| P08 — Service identity lifecycle and ENNI mapping | Reboot, replacement, provisioning change, migration and redundant handover cases | Open |
| P09 — Observation limitations | Tag stripping, capture loss, filtering, incomplete coverage and duplicate handling | Open |

## 10. Governance and evidence handling

Maintainer reviews proposed changes, records profile version and compatible generic ODPS version, and documents evidence and scope. Keep vendor and operator assumptions separate from generic data product semantics. Use anonymised or synthetic examples for public repositories; do not publish customer identifiers, live VLAN inventory, MAC addresses, packet captures or confidential operator documentation without appropriate permission. Keep raw evidence and source records in approved storage.

| Version | Date | Change |
| --- | --- | --- |
| 0.1.0 | TBD | Initial draft |
| 0.2.0 | 2026-12-16 | Added state-machine configuration, dependent assertions, freshness requirements and current-only data product boundary. |
