# OpenCCMWatcher — CityFibre Y.1731 behaviour profile

Companion specification for [OCCMW-001 — Passive Ethernet Service Continuity Data Product](OpenCCMWatcher-ODPS.md), following the [operator profile template](operator-profile-template.md).

## 1. Profile metadata and scope

| Property | Value |
| --- | --- |
| Operator name | CityFibre |
| Operator namespace (`operator_id`) | `cityfibre` |
| Profile ID (`profile_id`) | `cityfibre-wholesale-ftth` |
| Profile version | 0.2.0 |
| Status | Draft — proposed for operator review |
| Compatible generic ODPS | OCCMW-001 v0.5.0 |
| Proposed profile owner / maintainer | Matt Yarwood (subject to agreement) |
| Reviewer(s) | TBD |
| Last reviewed | Not yet reviewed by the proposed maintainer |
| Applicable service products and access technology | Wholesale FTTH Ethernet services towards RISPs; product and deployment coverage to confirm |
| Applicable ONT models / firmware / rollout cohorts | Unknown; to confirm |
| Draft date | 2026-12-16 |

**Source baseline:** NetMinded's OpenCCMWatcher ODPS v0.3.0 working draft (15–16 December 2026), incorporating prior operational observations. This companion is an extraction and generalisation of those operator-specific details, not a CityFibre-approved specification. Original evidence remains in the private working material; sample references and VLAN values below are synthetic, not live customer records.

Evidence status follows the template: documented, observed, provisional, validated or unknown. Values inherited from the working draft without traceable capture evidence are provisional; observed baseline mappings are explicitly labelled as such; operator documentation, representative captures and acceptance are still required. Confirm scope of each parameter rather than assuming every ONT follows the same behaviour.

## 2. Measurement context and topology

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Protocol / message | Ethernet CFM / Y.1731 CCM | Provisional — working-draft baseline |
| Originating device | ONT MEP | Provisional — working-draft baseline |
| Observation location | At a defined RISP observation point receiving wholesale service OAM; e.g. handover-facing observation or authorised mirror | Provisional — proposed measurement context; confirm supported capture locations |
| Observable direction | ONT towards RISP | Provisional — working-draft baseline |
| Maintenance domain boundary | Level 4 context; detailed MEP placement/orientation and boundary TBD | Provisional |
| ENNI / service topology and identifiers | Service association to ONT and ENNI; exact mapping source and scope TBD | Provisional |
| Redundant handovers, multi-homing and migration | TBD | Unknown |
| Service-to-ENNI association | Observation context or authoritative inventory; confirm how to map reliably | Provisional |
| OAM forwarding / termination / filtering | Confirm where CCMs are delivered, terminated or suppressed, and whether all relevant products expose them | Unknown |

The data product establishes evidence at the actual observation point, not at an assumed network boundary. Capture position, direction, service coverage and the integrity of the observation mechanism must be documented.

## 3. CCM and MEP behaviour

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| MEG level | 4 | Provisional — working-draft baseline; confirm scope |
| ONT-originating MEP identifier | 4 | Provisional — working-draft baseline; confirm whether fixed across cohorts |
| Other MEP IDs, direction and multiplicity | TBD | Unknown |
| Advertised CCM interval | 10 seconds | Provisional — working-draft baseline; confirm scope |
| Actual cadence, jitter and tolerances | TBD | Unknown |
| Destination MAC, EtherType, opcode and protocol-version constraints | Confirm from representative captures and applicable profile | Unknown |
| CCM sequence number semantics | Whether usable for missing-message inference, wrap, reset and duplicate handling TBD | Unknown |
| Status TLVs / other TLVs | TBD | Unknown |
| Behaviour during commissioning, suspension, reboot or replacement | TBD | Unknown |
| ONT model/firmware or service-profile variations | TBD | Unknown |

### State-machine configuration

The parameters below configure the generic ODPS current-state evaluator for the CityFibre reference implementation. The collector also uses the profile for CCM eligibility, interpretation and identity resolution.

| Input / rule | Draft CityFibre setting | Status |
| --- | --- | --- |
| Expected CCM interval | 10 seconds | Provisional; confirm applicable cohorts |
| Timeout multiplier | 3.5 (generic ODPS default) | Proposed; validate with operator |
| Derived continuity timeout | 35 seconds (10 × 3.5) | Proposed; not an operator SLA |
| Frame and stream eligibility | ONT-originated level 4 CCM; MEP ID 4 is the provisional baseline, scoped to actual observation point and stream | Validate scope, other MEPs and protocol constraints |
| Advertised interval discrepancy | Preserve observed interval separately; report mismatch; do not silently change configured 10-second expectation | Eligibility/tolerance rules to confirm |
| Recovery | Fresh eligible CCM restores Confirmed for its actual stream; reliable observation required | Generic rule; validate |
| UNI assertion | RDI set = no device/link at UNI; clear = link present, only while underlying observed stream is Confirmed | Draft interpretation; validate polarity, exclusivity and cohorts (section 7) |
| MA identity comparison | Provisioned mode only: compare observed MA name or documented identity equivalence against independent expected association using scoped VLAN pair | Validate inventory, name conventions and scope (section 5) |

The state machine reads latest observations and evaluates both arrivals and elapsed time. With reliable observation, continuity becomes Unconfirmed at 35 seconds without an eligible CCM; if capture reliability fails, continuity becomes Unknown. Reassess dependent states simultaneously. The precise tolerance for advertised interval discrepancies remains open; no contradictory expectation should be treated as reliable without an explicit validated rule. Expected parameters configure the evaluator, and observed evidence remains separate.

## 4. MA/MEG naming and service identity

CityFibre and its RISPs use an S-reference for subscriber services, comprising uppercase `S` followed by the numeric Service ID, according to the working draft. The reference may be derived from the transmitted MA/MEG name using the following conventions.

| Rule ID / version | Full-match pattern (case sensitive) | Transformation | Synthetic example MA/MEG → S-reference | Status |
| --- | --- | --- | --- | --- |
| CF-MEG-001 v1.0 | `^([0-9]+)-CFH4$` | Capture digits, strip leading zeros, prepend uppercase S | `00012345-CFH4` → `S12345` | Observed — working-draft baseline; confirm scope and mapping against inventory |
| CF-MEG-002 v0.1 | `^CF4([0-9]+)$` | Capture digits, strip leading zeros, prepend uppercase S | `CF4000067890` → `S67890` | Provisional; requires operator validation |

The first rule is the established project baseline from the previous draft. Confirm its applicability before treating it as an operator-approved validated rule. The second must remain a candidate until validated.

### Parsing and namespace

- Require a full, case-sensitive match of the decoded name. Strip only leading numeric zero padding from the captured group; reject an empty or all-zero identifier.
- Do not silently strip arbitrary prefix/suffix characters, change case or guess an identifier. No match returns a null service reference with `unrecognised_format`; invalid numeric content returns null with `invalid_identifier`.
- Preserve the original name, rule ID, rule version and validation status. In the generic ODPS, `service_reference` retains the S-reference for display and wholesale communication, and a validated `qualified_service_id` uses the namespace (e.g. `cityfibre:S12345`).
- A provisional mapping must not be used as a verified join. The previous draft's `cityfibre_service_reference` field is superseded in the generic schema by `service_reference`.
- Confirm the permitted MA/MEG character set, format, field length, padding/decoding details, naming variants, and whether there can be multiple MA/MEGs or MEPs for one service.
- Validate uniqueness scope and S-reference persistence through ONT replacement, suspension, re-provisioning, ENNI migration and possible identifier reuse.

## 5. VLAN encapsulation and provisioning consistency

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Encapsulation | Dual-tagged S-VLAN and C-VLAN service association | Provisional — working-draft baseline; confirm exceptions |
| Tag order / role | Outer S-VLAN, inner C-VLAN proposed; verify at each observation point | Provisional |
| TPIDs, permitted VLAN ranges, PCP/DEI | TBD; do not assume TPID values or tag roles in capture | Unknown |
| Tag preservation, translation or stripping | TBD by handover and observation interface | Unknown |
| VLAN uniqueness scope | Operator + relevant ENNI/port/observation context + tag pair proposed | Provisional; confirm actual scope |
| Association | Independent operator/ENNI/observation context + expected S-VLAN/C-VLAN pair in provisioned (non-discovery) mode; compare observed MA name or validated identity with expected inventory | Provisional — working-draft baseline |
| Provisioning inventory source and revision | Supplied by deployment/RISP; interface, authoritative source and freshness rules TBD | Unknown |
| Multiple legitimate identities or encapsulations | TBD | Unknown |

### MA name misconfiguration diagnostic (synthetic data)

In provisioned (non-discovery) mode, supply the expected MA/MEG name (or a documented validated identity equivalence) per independently identified service association. For dual-tagged services, the candidate key is operator + ENNI/observation context + S-VLAN/C-VLAN; confirm its uniqueness with CityFibre. Do not use the received MA name alone to locate the expected association: an incorrect name would defeat that comparison.

Assuming adequate observation, valid VLAN context and current inventory:

| Expected MA name | Observed MA name | S-VLAN | C-VLAN | Provisioning consistency |
| --- | --- | --- | --- | --- |
| 00012345-CFH4 | 00012345-CFH4 | 100 | 200 | Match |
| 00012345-CFH4 | 00067890-CFH4 | 100 | 200 | Mismatch |
| 00012345-CFH4 | OTHER-NAME | 100 | 200 | Mismatch if exact names are comparable, even if S-reference cannot be parsed |
| 00012345-CFH4 | No fresh comparable CCM | 100 | 200 | Unknown |

A mismatch supplies evidence of a possible MA misconfiguration or service provisioning inconsistency. It does not establish the cause, location or organisation responsible. Keep both expected and observed identities, the tag pair, context and inventory revision. A received CCM with an unexpected name can confirm continuity of that actual observed stream, subject to eligibility; it does not confirm continuity or UNI connectivity of the expected service.

Comparison requires fresh evidence. If the unexpected stream remains fresh, Mismatch can coexist with Unconfirmed continuity of the expected stream. If all relevant observations expire or become unreliable, consistency becomes Unknown. If matching and unexpected streams are both fresh, report Mismatch and preserve the latest evidence per distinct stream. Re-evaluate on arrivals, elapsed time, inventory changes and observation-quality changes.

In discovery mode, the same observed identities and VLAN tags may be reported, but the collector has no preconfigured expected service list and the comparison is **not applicable**. A discovered association is not proof that provisioning is correct.

## 6. Source MAC and equipment identity

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| CCM source MAC relationship to ONT identity | Source MAC observed in CCM; validate derivation and whether tied to physical ONT or logical MEP | Provisional |
| OUI / registered organisation / vendor prefixes | TBD; obtain validated examples by ONT model and capture context | Unknown |
| ONT vendors, models, hardware and firmware | TBD; avoid assigning vendors without supporting evidence | Unknown |
| MAC behaviour during reboot, replacement or migration | A change may indicate a different source or ONT replacement; validate circumstances | Provisional |
| Multiple MACs, locally administered or virtual MACs | TBD | Unknown |

An OUI lookup identifies a registered allocation holder, not necessarily a device manufacturer or model. Preserve source MAC observations and the lookup's provenance. Unexpected prefixes are not in themselves provisioning faults.

## 7. RDI and supplementary diagnostic interpretation

The CityFibre-specific working interpretation is that an asserted RDI indicates no device/link connected to the ONT customer-facing Ethernet UNI. This is an operator-specific interpretation, not a universal Y.1731 rule. It remains provisional pending CityFibre confirmation.

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| RDI = 1 | Indicates no device/link connected to the UNI under the stated CityFibre interpretation | Provisional — project working assumption; confirm exclusivity and scope |
| RDI = 0 | Indicates UNI link present under the proposed complementary interpretation | Provisional — validate cleared polarity and other defect conditions |
| Relationship to physical UNI | Current inference depends on a fresh eligible CCM from the associated observed stream | Required by generic ODPS; interpretation to validate |
| Equipment-specific behaviour | Validate across applicable ONT models, firmware, operating configurations | Unknown |
| CPE operational state or IP reachability | Not established by RDI alone | Generic ODPS limit |
| Additional status TLVs and meanings | TBD | Unknown |

### UNI state dependency and invalidation

| Associated observed CCM continuity | Last RDI value | Current UNI connectivity state |
| --- | --- | --- |
| Confirmed | 0, eligible and applicable | Connected |
| Confirmed | 1, eligible and applicable | Disconnected |
| Confirmed | Unavailable, ambiguous or ineligible | Unknown |
| Unconfirmed | Any | Unknown |
| Unknown | Any | Unknown |

Where the UNI assertion is excluded by an equipment/service profile, use Not applicable. In all other cases an unreliable or insufficient observation yields Unknown. A last-observed RDI flag is retained as an observation; it is not current UNI evidence after expiry. At the configured 35-second continuity timeout, publish Unconfirmed continuity and Unknown UNI state together; on loss of observation reliability publish Unknown for both. A fresh eligible CCM restores Confirmed continuity and permits reassessment of UNI connectivity from its RDI. Neither Connected nor Disconnected may coexist with Unconfirmed or Unknown continuity of the stream supporting that assertion.

Use controlled tests with UNI disconnected/reconnected, different CPE/power conditions and other defect states to establish which interpretation is supported. Do not infer customer equipment health, IP reachability or the root cause of a remote defect. Do not apply this rule outside confirmed or explicitly provisional test cohorts.

## 8. Data quality, publication and operational constraints

| Parameter | Expected behaviour / value | Evidence status / source |
| --- | --- | --- |
| Continuity timeout | Proposed 35 seconds for 10-second expected CCM interval | Provisional — generic ODPS calculation; validation pending |
| Observation health and recovery | Generic rules; actual collector detection of capture loss, filtering and failure TBD | Provisional |
| Capture and VLAN visibility | Confirm dual tags visible at the intended observation point; account for translation and stripping | Unknown |
| Duplicate and redundant capture handling | TBD | Unknown |
| Inventory freshness and lifecycle | TBD; never treat stale or ambiguous expected associations as definitive | Unknown |
| Maintenance / migration / ceased service behaviour | TBD | Unknown |

Continuous-collector targets from the generic ODPS: publish the updated current snapshot within one second of detection (including simultaneous dependent-state invalidation), assess observation health at least every ten seconds, publish a current-state heartbeat every 30 seconds, and treat missing heartbeat beyond 60 seconds as stale/unknown. These are design targets, not measured CityFibre network guarantees. On-demand captures must state their observation window and supported assertions.

The initial SQLite reference implementation stores latest CCM observations and current derived states in a common store. The profile defines their semantics and effective configuration; it does not mandate SQLite. Historical persistence, state-change history and temporal analysis are responsibilities of an external consumer, not the collector or state machine. A polling NMS may miss brief intermediate states.

## 9. Validation and acceptance — proposed review checklist

| Profile test | Evidence required | Status |
| --- | --- | --- |
| P01 — CCM parameters | Confirm level 4, MEP ID 4, 10-second interval and observed direction across relevant service/equipment cohorts | Open |
| P02 — Identifier rules | Confirm first naming convention, alternative format, additional variants, S-reference equivalence and uniqueness | Open |
| P03 — VLAN mapping | Verify S/C tag order, TPIDs, visibility, VLAN scope and expected associations | Open |
| P04 — Timing | Test 35-second expiry without new CCMs, recovery, advertised/configured interval discrepancy, observation/evaluator failure and heartbeat expiry | Open |
| P05 — RDI | Confirm set/clear semantics and exclusivity through UNI connect/disconnect and other-defect tests; validate cohorts, timeout/observation failure invalidation and fresh-CCM reassessment | Open |
| P06 — MAC/OUI | Confirm observed OUI/registrants, ONT model associations and MAC behaviour during replacement | Open |
| P07 — Provisioning consistency | Test incorrect MA name on independently identified provisioned VLAN pair (including unparseable names), concurrent identities, stale evidence, mismatch while expected continuity is Unconfirmed, scoped VLAN collisions and discovery-mode non-applicability | Open |
| P08 — Service lifecycle and ENNI | Validate service-to-ENNI mapping, migration, replacement, identifier persistence and redundancy | Open |
| P09 — Collection limitations | Validate filtering, tag changes, capture loss and duplicate behaviour across observation designs | Open |

## 10. Governance and evidence handling

Matt Yarwood is the proposed profile maintainer; agreement and operator review are not yet established. The profile should be maintained independently of the generic ODPS. Changes to expected network behaviour should update this profile's version, evidence and scope; changes to generic record semantics belong in the generic specification.

Use sanitised or synthetic examples for GitHub. Keep live S-references, VLAN inventory, equipment MAC addresses, private captures and non-public configuration details out of a public repository unless authorised. Do not assume the working draft or this draft is approved for public distribution.

| Version | Date | Change |
| --- | --- | --- |
| 0.1.0 | 2026-12-16 | Initial candidate extracted from prior working ODPS; added profile review and evidence requirements |
| 0.2.0 | 2026-12-16 | Added effective state-machine configuration, RDI/UNI state dependency, provisioned MA-name validation and current-only publication boundary. |
