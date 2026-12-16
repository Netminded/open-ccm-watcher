# OpenCCMWatcher

OpenCCMWatcher is a community project enabling network
operators and retail internet service providers (RISPs)
to derive operational information from Ethernet Continuity
Check Messages (CCMs).

## Why OpenCCMWatcher?

Many wholesale FTTH networks support Ethernet OAM
(IEEE 802.1ag / ITU-T Y.1731). Where ONTs transmit CCMs,
passive observation provides an opportunity to gain
additional visibility into subscriber service continuity.

OpenCCMWatcher aims to make this capability accessible,
interoperable and useful to network operations teams.

## Community vision

OpenCCMWatcher seeks to encourage wider adoption of
Ethernet OAM across the FTTH industry.

Our objectives are to:

- Encourage more FTTH network operators to enable
  CCM transmission on their ONTs.
- Encourage more RISPs to consume CCM telemetry
  for operational benefit.
- Encourage OLT and ONT vendors to share configuration
  guidance and implementation knowledge.
- Develop common data models, open-source tools and
  operational best practices.
- Demonstrate the mutual operational and commercial
  benefits of Ethernet OAM across wholesale and
  retail network boundaries.

By reducing the barriers to both enabling and consuming
CCM telemetry, the community aims to make Ethernet OAM
a widely adopted service assurance capability across
open-access FTTH networks.

## Operational capabilities

The initial project focuses on:

- ONT Ethernet continuity monitoring.
- Customer-facing UNI connectivity diagnostics.
- ENNI continuity monitoring.
- Automatic discovery of transmitting ONTs.
- Wholesale service identifier correlation.

These capabilities complement existing Layer 3
monitoring and troubleshooting techniques.

## Project workstreams

### Continuous monitoring

A Linux-based Python collector and state machine
providing current operational data for consumption
by network monitoring systems.

### On-demand diagnostics

Router CLI procedures, diagnostic workflows and
AI-assisted interpretation of CCM observations.

### Data product specification

A common, technology-independent Open Data Product
Specification (ODPS) defines the data elements,
operational assertions and their interpretation.

Operator-specific profiles describe network-specific
CCM behaviour and configuration requirements.

### Vendor configuration

Community-contributed configuration guides describing
how to enable CCM transmission on ONTs across different
OLT and ONT vendor platforms.

This workstream aims to help FTTH operators make
Ethernet OAM telemetry available to their RISP partners.

## Documentation

- [OpenCCMWatcher ODPS](odps/OpenCCMWatcher-ODPS.md)
- [CityFibre operator profile](odps/operator-profiles/CityFibre-Y1731-operator-profile.md)
- [Operator profile template](odps/operator-profiles/operator-profile-template.md)
- [Continuous monitor v0.1.0 specification](continuous-monitor/continuous-monitor-specification-v0.1.0.md)

- [Vendor configuration guides](vendor-configuration/README.md)

## Repository structure

| Directory | Purpose |
|---|---|
| odps | Data product specifications and operator profiles |
| continuous-monitor | Continuous passive monitoring |
| on-demand-diagnostics | Router CLI diagnostic procedures |
| ai-prompts | AI-assisted interpretation and diagnostics |
| integrations | Community monitoring system integrations |
| vendor-configuration | OLT and ONT configuration guides |
| roadmap | Proposed enhancements and future development |

## Community contributions

We welcome contributions from wholesale network operators,
RISPs, OLT and ONT vendors, network engineers,
monitoring platform developers and researchers.

Areas of particular interest include:

- Additional operator behaviour profiles.
- Vendor-specific OLT and ONT configuration guides.
- Router-specific collection and diagnostic procedures.
- Monitoring system integrations.
- Validation of operational assertions.
- Diagnostic use cases and AI prompts.
- Improvements to the reference implementation.

Use GitHub Issues and pull requests to propose improvements,
report problems and contribute to the project.

Please use synthetic or anonymised data in public
contributions. Do not include live subscriber identifiers,
confidential network configurations or private captures.

## Project status

Early development. The initial reference implementation
and operator profiles are being developed and validated.

The CityFibre profile is a community working draft
pending operator review.

## Founding organisation

Initiated by [NetMinded](https://netminded.co.uk)
as a collaborative industry project.

## Licence

OpenCCMWatcher is licensed under the
[Apache License 2.0](LICENSE).

Copyright 2026 SeeThru Networks Ltd trading as NetMinded.
