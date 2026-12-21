# Copyright 2026 SeeThru Networks Ltd trading as NetMinded
# SPDX-License-Identifier: Apache-2.0
"""Live passive CCM collector using dumpcap's filtered binary stdout."""
import argparse
import os
import selectors
import signal
import sqlite3
import struct
import subprocess
import sys
import time
import uuid
from pathlib import Path
from common import boot_id,connect,decode,load_config,upsert,utc

class PcapStream:
    """Incremental reader for classic pcap, Ethernet only."""
    def __init__(self):
        self.buf=bytearray();self.endian=None;self.scale=None;self.snap=0
    def feed(self,chunk):
        self.buf.extend(chunk)
        if self.endian is None:
            if len(self.buf)<24:return []
            magic=bytes(self.buf[:4])
            fmt={b'\xd4\xc3\xb2\xa1':('<',1e-6),b'\xa1\xb2\xc3\xd4':('>',1e-6),
                 b'\x4d\x3c\xb2\xa1':('<',1e-9),b'\xa1\xb2\x3c\x4d':('>',1e-9)}
            if magic not in fmt:raise ValueError("Expected classic pcap (dumpcap -P)")
            self.endian,self.scale=fmt[magic]
            _,_,_,_,snap,link=struct.unpack_from(self.endian+"HHIIII",self.buf,4)
            if link&0xffff!=1 or not 1<=snap<=262144:raise ValueError("Unsupported capture link or snaplength")
            self.snap=snap;del self.buf[:24]
        results=[]
        while len(self.buf)>=16:
            sec,frac,cap,orig=struct.unpack_from(self.endian+"IIII",self.buf)
            if cap>self.snap or cap>orig:raise ValueError("Invalid record")
            if len(self.buf)<16+cap:break
            results.append((sec+frac*self.scale,bytes(self.buf[16:16+cap])))
            del self.buf[:16+cap]
        return results

def interface_working(iface):
    try:
        base=Path("/sys/class/net")/iface
        if not base.is_dir():return False
        if (base/"operstate").read_text().strip() in ("down","lowerlayerdown","notpresent"):return False
        carrier=base/"carrier"
        return not carrier.exists() or carrier.read_text().strip()!="0"
    except OSError:return False

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--config",required=True);a=p.parse_args()
    c=load_config(a.config);os.umask(0o077)
    db=connect(c["db_path"]);session=uuid.uuid4().hex;hostboot=boot_id()
    start=time.monotonic_ns(); stopping=False; proc=None; count=0; last_health=0; was_working=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    def health(now,working,reason):
        nonlocal last_health
        upsert(db,"collector_health",dict(observation_point_id=c["observation_point_id"],enni_id=c["enni_id"],
            capture_session_id=session,capture_working=int(working),heartbeat_at=utc(),heartbeat_monotonic_ns=now,
            session_started_monotonic_ns=start,boot_id=hostboot,health_reason=reason),["observation_point_id","enni_id"])
        last_health=now
    # A newly opened capture is not working until its pcap header arrives.
    health(start,False,"capture_starting")
    excluded=" and ".join("not ether src "+m for m in sorted(c["excluded_source_macs"]))
    # VLAN clauses deliberately nested to account for the changing libpcap offsets.
    bpf="(ether proto 0x8902 or (vlan and (ether proto 0x8902 or (vlan and ether proto 0x8902))))"
    if excluded:bpf=excluded+" and "+bpf
    try:
        proc=subprocess.Popen(["dumpcap","-i",c["capture_interface"],"-p","-P","-s","128","-f",bpf,"-w","-"],
            stdout=subprocess.PIPE,stderr=None,bufsize=0)
        parser=PcapStream();sel=selectors.DefaultSelector()
        sel.register(proc.stdout,selectors.EVENT_READ)
        while not stopping:
            ready=sel.select(timeout=0.5);now=time.monotonic_ns()
            records=[]
            if ready:
                chunk=os.read(proc.stdout.fileno(),65536)
                if not chunk:raise RuntimeError("Capture subprocess ended")
                records=parser.feed(chunk)
            if proc.poll() is not None:raise RuntimeError("Capture subprocess failed")
            working=parser.endian is not None and interface_working(c["capture_interface"])
            if working and (not was_working or now-last_health>=c["collector_heartbeat_timeout_seconds"]*1e9):
                # New healthy interval; old observations remain visible but stale.
                session=uuid.uuid4().hex;start=now
            # Use actual capture wall-clock for observation and estimate matching
            # monotonic timestamp from its age, not from delayed pipe processing.
            if records and working:
                wall=time.time()
                db.execute("BEGIN IMMEDIATE")
                try:
                    for ts,packet in records:
                        row=decode(packet,c)
                        if row is None:continue
                        age=max(0,wall-ts)
                        mono=now-int(age*1e9)
                        if mono<start and age>c["ccm_interval_seconds"]:continue
                        row.update(last_ccm_received=utc(ts),last_ccm_received_monotonic_ns=max(start,mono),capture_session_id=session)
                        upsert(db,"observations",row,["stream_id"]);count+=1
                    db.execute("COMMIT")
                except Exception:
                    db.execute("ROLLBACK");raise
            if working!=was_working or now-last_health>=c["collector_heartbeat_period_seconds"]*1e9:
                health(now,working,"capture_running" if working else "capture_not_ready")
            was_working=working
    except Exception as e:
        print(f"collector stopped: {e}",file=sys.stderr)
        return 1
    finally:
        try:health(time.monotonic_ns(),False,"capture_stopped")
        except sqlite3.Error: pass
        if proc and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=3)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        db.close()
        print(f"eligible frames processed: {count}",file=sys.stderr)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
