# Copyright 2026 SeeThru Networks Ltd trading as NetMinded
# SPDX-License-Identifier: Apache-2.0
"""Synthetic and optional private capture verification; no capture bundled."""
import argparse
import json
import struct
import tempfile
import unittest
from pathlib import Path
from common import connect,decode,load_config,upsert,utc
from collector import PcapStream
from state_machine import evaluate

BASE=Path(__file__).parent
def frame(name="00012345-CFH4",rdi=0,src=b"\x02\x00\x00\x00\x00\x01",vid=200):
    ma=name.encode()
    maid=(bytes([1,32,len(ma)])+ma).ljust(48,b"\0")
    ccm=bytes([4<<5,1,(rdi<<7)|5,70])+b"\0"*4+b"\0\x04"+maid+b"\0"*16+b"\0"
    return b"\x01\x80\xc2\x00\x00\x34"+src+struct.pack("!HHH",0x8100,vid,0x8902)+ccm

def pcapng_frames(path):
    data=Path(path).read_bytes();p=0;end="<";links=[]
    while p+12<=len(data):
        if data[p:p+4]==b'\x0a\x0d\x0d\x0a':
            end="<" if data[p+8:p+12]==b'\x4d\x3c\x2b\x1a' else ">";links=[]
        kind,size=struct.unpack_from(end+"II",data,p)
        if size<12 or p+size>len(data) or struct.unpack_from(end+"I",data,p+size-4)[0]!=size:raise ValueError("invalid pcapng")
        b=data[p+8:p+size-4]
        if kind==1:links.append(struct.unpack_from(end+"H",b)[0])
        elif kind==6:
            interface,_,_,cap,_=struct.unpack_from(end+"IIIII",b)
            if links[interface]==1:yield b[20:20+cap]
        p+=size

class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        c=json.loads((BASE/"config.example.json").read_text())
        c["db_path"]=str(Path(self.tmp.name)/"test.sqlite")
        c["configured_s_vlan"]=1234;c["single_tag_role"]="c_vlan"
        cfg=Path(self.tmp.name)/"cfg.json";cfg.write_text(json.dumps(c))
        self.c=load_config(cfg);self.db=connect(c["db_path"])
        self.t=100_000_000_000;self.start=self.t
    def tearDown(self):self.db.close();self.tmp.cleanup()
    def health(self,t,working=1,s="session"):
        c=self.c
        upsert(self.db,"collector_health",dict(observation_point_id=c["observation_point_id"],enni_id=c["enni_id"],capture_session_id=s,
          capture_working=working,heartbeat_at=utc(),heartbeat_monotonic_ns=t,session_started_monotonic_ns=self.start,boot_id="testboot",health_reason="test"),
          ["observation_point_id","enni_id"])
    def observe(self,t,packet,s="session"):
        row=decode(packet,self.c);self.assertIsNotNone(row)
        row.update(last_ccm_received=utc(),last_ccm_received_monotonic_ns=t,capture_session_id=s)
        upsert(self.db,"observations",row,["stream_id"]);return row["stream_id"]
    def eval(self,t):
        evaluate(self.db,self.c,now=t,hostboot="testboot")
        q=self.db.execute("SELECT enni_status FROM enni_state").fetchone()[0]
        return q
    def ontuni(self,key):return tuple(self.db.execute("SELECT ont_status,uni_status FROM current_state WHERE stream_id=?",(key,)).fetchone())
    def test_decoder(self):
        r=decode(frame(),self.c);self.assertEqual((r["service_reference"],r["c_vlan"],r["s_vlan"],r["s_vlan_source"]),("S12345",200,1234,"configured"))
        self.assertEqual(decode(frame("CF4000067890",rdi=1),self.c)["service_reference"],"S67890")
        self.assertIsNone(decode(frame("OTHER"),self.c)["service_reference"])
        self.c["excluded_source_macs"]={"02:00:00:00:00:01"};self.assertIsNone(decode(frame(),self.c))
    def test_startup(self):
        self.health(self.t);self.assertEqual(self.eval(self.t),2)
        self.health(self.t+35_000_000_000);self.assertEqual(self.eval(self.t+35_000_000_000),1)
    def test_expiry_and_recovery(self):
        self.health(self.t);key=self.observe(self.t,frame(rdi=1))
        self.assertEqual(self.eval(self.t),3);self.assertEqual(self.ontuni(key),(3,1))
        before=self.t+34_999_000_000;self.health(before)
        self.assertEqual(self.eval(before),3);self.assertEqual(self.ontuni(key),(3,1))
        end=self.t+35_000_000_000;self.health(end)
        self.assertEqual(self.eval(end),1);self.assertEqual(self.ontuni(key),(2,2))
        self.observe(end+1,frame(rdi=0));self.assertEqual(self.eval(end+1),3);self.assertEqual(self.ontuni(key),(3,3))
        self.health(end+2,working=0);self.assertEqual(self.eval(end+2),2);self.assertEqual(self.ontuni(key),(2,2))
    def test_collective(self):
        self.health(self.t);a=self.observe(self.t,frame())
        b=self.observe(self.t+20_000_000_000,frame("CF4000067890",src=b"\x02\x00\x00\x00\x00\x02",vid=201))
        end=self.t+35_000_000_000;self.health(end)
        self.assertEqual(self.eval(end),3);self.assertEqual(self.ontuni(a),(2,2));self.assertEqual(self.ontuni(b),(3,3))
        self.start=end;self.health(end,s="new")
        self.assertEqual(self.eval(end),2);self.assertEqual(self.ontuni(b),(2,2))
    def test_stale_heartbeat(self):
        self.health(self.t);key=self.observe(self.t,frame())
        self.assertEqual(self.eval(self.t+15_000_000_000),2);self.assertEqual(self.ontuni(key),(2,2))
    def test_partial_pcap_stream(self):
        pkt=frame();b=b"\xd4\xc3\xb2\xa1"+struct.pack("<HHIIII",2,4,0,0,128,1)+struct.pack("<IIII",100,0,len(pkt),len(pkt))+pkt
        stream=PcapStream();result=[]
        for i in range(0,len(b),7):result += stream.feed(b[i:i+7])
        self.assertEqual(result,[(100,pkt)])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pcapng");a=p.parse_args()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestMonitor))
    if not result.wasSuccessful():raise SystemExit(1)
    if a.pcapng:
        c=load_config(BASE/"config.example.json");c["configured_s_vlan"]=1234;c["single_tag_role"]="c_vlan"
        packets=list(pcapng_frames(a.pcapng));decoded=[r for packet in packets if (r:=decode(packet,c)) is not None]
        keys={r["stream_id"] for r in decoded}
        print(f"Private capture: {len(packets)} packets, {len(decoded)} eligible, {len(keys)} distinct streams")
        print("Names interpreted:",sum(bool(r["service_reference"]) for r in decoded))
