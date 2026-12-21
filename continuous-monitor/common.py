# Copyright 2026 SeeThru Networks Ltd trading as NetMinded
# SPDX-License-Identifier: Apache-2.0
"""Current-only data contract for OpenCCMWatcher v0.1.0."""
import datetime as dt
import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

INTERVALS = {1: .003333, 2: .01, 3: .1, 4: 1, 5: 10, 6: 60, 7: 600}
TPIDS = {0x8100, 0x88a8, 0x9100}
MAC_RE = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")
SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
 stream_id TEXT PRIMARY KEY, operator_id TEXT NOT NULL,
 profile_id TEXT NOT NULL, profile_version TEXT NOT NULL,
 observation_point_id TEXT NOT NULL, enni_id TEXT NOT NULL,
 meg_name TEXT NOT NULL, meg_level INTEGER NOT NULL, mep_id INTEGER NOT NULL,
 source_mac TEXT NOT NULL, s_vlan INTEGER, c_vlan INTEGER,
 s_vlan_source TEXT NOT NULL, c_vlan_source TEXT NOT NULL, vlan_tags TEXT NOT NULL,
 ccm_interval_seconds REAL NOT NULL, rdi INTEGER CHECK(rdi IN (0,1)),
 service_reference TEXT, qualified_service_id TEXT,
 service_reference_validation_state TEXT NOT NULL,
 identifier_rule_id TEXT, identifier_rule_version TEXT,
 last_ccm_received TEXT NOT NULL, last_ccm_received_monotonic_ns INTEGER NOT NULL,
 capture_session_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS collector_health (
 observation_point_id TEXT NOT NULL, enni_id TEXT NOT NULL, capture_session_id TEXT NOT NULL,
 capture_working INTEGER NOT NULL CHECK(capture_working IN (0,1)),
 heartbeat_at TEXT NOT NULL, heartbeat_monotonic_ns INTEGER NOT NULL,
 session_started_monotonic_ns INTEGER NOT NULL, boot_id TEXT NOT NULL, health_reason TEXT NOT NULL,
 PRIMARY KEY (observation_point_id,enni_id)
);
CREATE TABLE IF NOT EXISTS current_state (
 stream_id TEXT PRIMARY KEY, observation_point_id TEXT NOT NULL, enni_id TEXT NOT NULL,
 capture_session_id TEXT NOT NULL, service_reference TEXT, qualified_service_id TEXT,
 service_reference_validation_state TEXT NOT NULL,
 ont_status INTEGER NOT NULL CHECK(ont_status IN (2,3)), continuity_state TEXT NOT NULL,
 ont_status_reason TEXT NOT NULL, uni_status INTEGER NOT NULL CHECK(uni_status IN (1,2,3)),
 uni_status_reason TEXT NOT NULL, last_ccm_received TEXT,
 evaluated_at TEXT NOT NULL, published_at TEXT NOT NULL,
 observation_quality_state TEXT NOT NULL, profile_id TEXT NOT NULL, profile_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS enni_state (
 observation_point_id TEXT NOT NULL, enni_id TEXT NOT NULL, capture_session_id TEXT NOT NULL,
 enni_status INTEGER NOT NULL CHECK(enni_status IN (1,2,3)), enni_status_reason TEXT NOT NULL,
 enni_continuity_state TEXT NOT NULL, last_ccm_received TEXT,
 discovered_stream_count INTEGER NOT NULL, fresh_stream_count INTEGER NOT NULL,
 observation_quality_state TEXT NOT NULL, evaluated_at TEXT NOT NULL, published_at TEXT NOT NULL,
 profile_id TEXT NOT NULL, profile_version TEXT NOT NULL,
 PRIMARY KEY(observation_point_id,enni_id)
);
"""

def utc(seconds=None):
    return dt.datetime.fromtimestamp(time.time() if seconds is None else seconds, dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z")

def boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()

def load_config(path):
    c=json.loads(Path(path).read_text())
    for k in ("operator_id","profile_id","profile_version","observation_point_id","enni_id","capture_interface","db_path"):
        if not isinstance(c.get(k),str) or not c[k].strip(): raise ValueError(f"Missing {k}")
    for k in ("ccm_interval_seconds","continuity_timeout_multiplier","state_evaluation_period_seconds","collector_heartbeat_period_seconds","collector_heartbeat_timeout_seconds"):
        if not isinstance(c.get(k),(float,int)) or not 0<c[k]<3600: raise ValueError(f"Invalid {k}")
    if c["collector_heartbeat_timeout_seconds"] <= c["collector_heartbeat_period_seconds"]: raise ValueError("Heartbeat timeout must exceed heartbeat period")
    for m in c.get("excluded_source_macs",[]):
        if not MAC_RE.fullmatch(m.lower()): raise ValueError("Invalid excluded MAC")
    c["excluded_source_macs"]={m.lower() for m in c.get("excluded_source_macs",[])}
    if c.get("configured_s_vlan") is not None and not 1<=c["configured_s_vlan"]<=4094: raise ValueError("Invalid configured_s_vlan")
    if c.get("single_tag_role") not in ("c_vlan","s_vlan","unknown"): raise ValueError("Invalid single_tag_role")
    if c.get("operating_mode")!="discovery": raise ValueError("Only discovery mode is supported")
    c["timeout_ns"]=int(c["ccm_interval_seconds"]*c["continuity_timeout_multiplier"]*1e9)
    return c

def connect(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA busy_timeout=5000")
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    return db

def upsert(db, table, row, key):
    # Table and column identifiers come only from internal constants/dictionaries.
    columns=list(row)
    updates=",".join(f"{x}=excluded.{x}" for x in columns if x not in key)
    db.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)}) ON CONFLICT ({','.join(key)}) DO UPDATE SET {updates}",[row[k] for k in columns])

def mac(raw): return ":".join(f"{x:02x}" for x in raw)

def decode(frame, c):
    """Accept eligible Ethernet CFM CCMs; never store packet payload."""
    if len(frame)<14: return None
    src=mac(frame[6:12])
    if src in c["excluded_source_macs"]: return None
    et=int.from_bytes(frame[12:14],"big"); off=14; tags=[]
    while et in TPIDS:
        if len(tags)>=2 or len(frame)<off+4: return None
        tags.append({"tpid":et,"vid":int.from_bytes(frame[off:off+2],"big")&4095})
        et=int.from_bytes(frame[off+2:off+4],"big");off+=4
    if et!=0x8902: return None
    data=frame[off:]
    # Common header + sequence/MEP/48-byte MAID + reserved CCM fields.
    if len(data)<74 or data[1]!=1 or data[0]&31 or data[3]!=70: return None
    level=data[0]>>5; mep=int.from_bytes(data[8:10],"big")
    if level!=c["expected_meg_level"] or (c.get("expected_mep_id") is not None and mep!=c["expected_mep_id"]): return None
    interval=INTERVALS.get(data[2]&7)
    if interval!=c["ccm_interval_seconds"]: return None
    maid=data[10:58]
    i=1 if maid[0]==1 else 2+maid[1]
    if i+2>len(maid) or maid[i+1]<1 or i+2+maid[i+1]>len(maid): return None
    raw=maid[i+2:i+2+maid[i+1]]
    try: name=raw.decode("ascii")
    except UnicodeDecodeError: name="hex:"+raw.hex()
    if not name.isprintable(): name="hex:"+raw.hex()
    service=None; rule=None; ver=None
    for pat,r,v in [(r"([0-9]+)-CFH4","CF-MEG-001","1.0"),(r"CF4([0-9]+)","CF-MEG-002","0.1")]:
        m=re.fullmatch(pat,name)
        if m:
            digits=m.group(1).lstrip("0")
            if digits: service="S"+digits;rule=r;ver=v
            break
    sv=None;cv=None;ss="unknown";cs="unknown"
    if len(tags)==2:
        sv,cv=tags[0]["vid"],tags[1]["vid"];ss=cs="observed"
    elif len(tags)==1:
        if c["single_tag_role"]=="c_vlan":cv=tags[0]["vid"];cs="observed"
        elif c["single_tag_role"]=="s_vlan":sv=tags[0]["vid"];ss="observed"
    expected=c.get("configured_s_vlan")
    if sv is not None and expected is not None and sv!=expected: return None
    if sv is None and expected is not None:sv=expected;ss="configured"
    # MAC additionally disambiguates concurrent transmitters. A replacement may
    # create a new stream; merging/reconciliation is deliberately deferred.
    tag_json=json.dumps(tags,separators=(",",":"))
    key=[c["operator_id"],c["observation_point_id"],c["enni_id"],sv,cv,tag_json,maid.hex(),level,mep,src]
    return dict(stream_id=hashlib.sha256(json.dumps(key,separators=(",",":")).encode()).hexdigest(),
        operator_id=c["operator_id"],profile_id=c["profile_id"],profile_version=c["profile_version"],
        observation_point_id=c["observation_point_id"],enni_id=c["enni_id"],meg_name=name,
        meg_level=level,mep_id=mep,source_mac=src,s_vlan=sv,c_vlan=cv,s_vlan_source=ss,c_vlan_source=cs,
        vlan_tags=tag_json,ccm_interval_seconds=interval,rdi=(data[2]>>7)&1,service_reference=service,
        qualified_service_id=None,service_reference_validation_state="provisional" if service else "unresolved",
        identifier_rule_id=rule,identifier_rule_version=ver)
