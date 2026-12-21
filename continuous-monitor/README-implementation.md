# Continuous monitor — initial implementation v0.1.0

This reference implementation uses Python 3.10+ and Wireshark's dumpcap on Linux. It continuously captures only eligible filtered CCMs, decodes their header fields and writes latest observations and collector health. A separate evaluator publishes ONT, UNI and ENNI current state. The source scripts are licensed Apache-2.0.

## Files

- common.py: decoder, configuration, current SQLite schema and helpers
- collector.py: live filtered capture via dumpcap (PCAP pipe, not a file)
- state_machine.py: independent periodic state evaluator
- config.example.json: public example with placeholder deployment values
- test_monitor.py: synthetic decoder, state, timeout and pipe parser tests; optional offline pcapng test

## Development

Run from the continuous-monitor directory:

    python3 test_monitor.py

Optional private capture test (do not commit actual captures):

    python3 test_monitor.py --pcapng /path/to/private/capture.pcap

## Deployment

Install/use the dumpcap supplied by Wireshark on the target Linux host.
Create a local configuration from config.example.json, outside the shared
source tree. Set the observation point, ENNI, interface, S-VLAN (if known),
observed single-tag role, excluded source MACs and database location.
The database parent directory must exist and be writable by both processes.

Use an operational account with capture permission for collector and the
same database access for evaluator. For an isolated short demonstration
where dumpcap has not been granted capture permission, run both as the
same privileged account, with the database in a private directory. Do not
change promiscuous mode or grant new broad capture permissions casually.
The capture uses -p to avoid enabling promiscuity itself.

From the deployment root, in two terminals:

    python3 continuous-monitor/collector.py --config config/local.json
    python3 continuous-monitor/state_machine.py --config config/local.json

The example database path is relative to the working directory. The
collector requires access to dumpcap. Run both from the same directory
and with the same config. Stop each with Ctrl+C when finished.

## Current state

Read SQLite tables observations, current_state, enni_state and collector_health.
For example, from a local SQLite command-line client:

    sqlite3 -readonly data/open-ccm-watcher.sqlite 'SELECT enni_id,enni_status,discovered_stream_count,fresh_stream_count,enni_status_reason FROM enni_state;'

Poll the published_at timestamp; treat stale evaluator output as unknown.
State encoding: 1 red, 2 amber, 3 green. ONT status has no red in v0.1.0.
ENNI red means no eligible CCMs within the timeout while capture is working;
it does not prove a fault. The UNI interpretation is provisional.

## Limitations

Live dumpcap compatibility, capture header timing and interface-health reporting
must be validated on the target host. The monitoring observes local capture
health, not the integrity of an upstream mirror. The dumpcap process is
terminated on error; restart manually. The reference decoder is limited to
the initial CityFibre draft profile. The two documented MA naming conventions
are accepted as provisional candidates; no validated qualified service ID is
asserted. Observed VLAN tags and configured VLAN metadata retain their
provenance separately. Source MAC is included in the stream key to avoid
merging concurrent transmitters; replacement reconciliation is deferred.
Only the latest observations and current states are retained.
