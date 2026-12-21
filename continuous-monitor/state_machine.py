# Copyright 2026 SeeThru Networks Ltd trading as NetMinded
# SPDX-License-Identifier: Apache-2.0
"""Independent timer-driven state evaluator, using current observations only."""
import argparse
import os
import signal
import time
from common import boot_id, connect, load_config, upsert, utc

def evaluate(db,c,now=None,hostboot=None):
    now=time.monotonic_ns() if now is None else now
    hostboot=boot_id() if hostboot is None else hostboot
    stamp=utc()
    scope=(c["observation_point_id"],c["enni_id"])
    db.execute("BEGIN IMMEDIATE")
    try:
        h=db.execute("SELECT * FROM collector_health WHERE observation_point_id=? AND enni_id=?",scope).fetchone()
        session=h["capture_session_id"] if h else ""
        healthy=bool(h and h["capture_working"]==1 and h["boot_id"]==hostboot and
                     0<=now-h["heartbeat_monotonic_ns"]<c["collector_heartbeat_timeout_seconds"]*1e9)
        quality="working" if healthy else "unknown"
        rows=db.execute("SELECT * FROM observations WHERE observation_point_id=? AND enni_id=?",scope).fetchall()
        active=[r for r in rows if r["capture_session_id"]==session and r["profile_id"]==c["profile_id"] and r["profile_version"]==c["profile_version"]]
        fresh=[]
        for r in rows:
            current=r["capture_session_id"]==session and r["profile_id"]==c["profile_id"] and r["profile_version"]==c["profile_version"]
            f=healthy and current and 0<=now-r["last_ccm_received_monotonic_ns"]<c["timeout_ns"]
            if f:fresh.append(r)
            reason="ccm_fresh" if f else "collector_unhealthy" if not healthy else "ccm_timeout" if current else "no_current_session_evidence"
            continuity="confirmed" if f else "unconfirmed" if healthy and current and now>=r["last_ccm_received_monotonic_ns"] else "unknown"
            ont=3 if f else 2
            uni=3 if f and r["rdi"]==0 else 1 if f and r["rdi"]==1 else 2
            ur="rdi_clear" if uni==3 else "rdi_set" if uni==1 else "rdi_unknown" if f else "continuity_unavailable"
            row=dict(stream_id=r["stream_id"],observation_point_id=scope[0],enni_id=scope[1],capture_session_id=session,
                service_reference=r["service_reference"],qualified_service_id=r["qualified_service_id"],
                service_reference_validation_state=r["service_reference_validation_state"],ont_status=ont,
                continuity_state=continuity,ont_status_reason=reason,uni_status=uni,uni_status_reason=ur,
                last_ccm_received=r["last_ccm_received"],evaluated_at=stamp,published_at=stamp,observation_quality_state=quality,
                profile_id=c["profile_id"],profile_version=c["profile_version"])
            upsert(db,"current_state",row,["stream_id"])
        if not healthy: status,reason=2,"collector_unhealthy"
        elif fresh:status,reason=3,"ccm_present"
        elif now-h["session_started_monotonic_ns"]>=c["timeout_ns"]:status,reason=1,"no_ccm_within_timeout"
        else:status,reason=2,"startup_observation_window"
        # Discovery mode cannot prove all provisioned streams are down.
        underlying="confirmed" if status==3 else "unknown"
        latest=max(active,key=lambda r:r["last_ccm_received_monotonic_ns"])["last_ccm_received"] if active else None
        row=dict(observation_point_id=scope[0],enni_id=scope[1],capture_session_id=session,enni_status=status,
            enni_status_reason=reason,enni_continuity_state=underlying,last_ccm_received=latest,
            discovered_stream_count=len(active),fresh_stream_count=len(fresh),observation_quality_state=quality,
            evaluated_at=stamp,published_at=stamp,profile_id=c["profile_id"],profile_version=c["profile_version"])
        upsert(db,"enni_state",row,["observation_point_id","enni_id"])
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK");raise

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--config",required=True);a=p.parse_args()
    c=load_config(a.config);os.umask(0o077); db=connect(c["db_path"]); stop=False
    def end(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGINT,end);signal.signal(signal.SIGTERM,end)
    try:
        while not stop:
            evaluate(db,c);time.sleep(c["state_evaluation_period_seconds"])
    finally: db.close()
if __name__=="__main__":main()
