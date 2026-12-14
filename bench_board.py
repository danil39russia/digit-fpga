"""Run after configuration. Compares every test response against exported INT8."""
import csv, json, sys, math
from pathlib import Path
from demo import Link, find_port
path = sys.argv[1] if len(sys.argv)>1 else find_port()
link = Link(path)
base = Path(__file__).parent/"results"
rows = []
try:
    with (base/"predictions.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["split"]!="test": continue
            digit,ms = link.send(r["text"])
            rows.append([r["text"],int(r["y"]),int(r["INT8"]),digit,round(ms,4)])
finally:
    link.close()
assert len(rows)==395
with (base/"hardware.csv").open("w",encoding="utf-8-sig",newline="") as f:
    csv.writer(f).writerows([["text","label","int8","fpga","roundtrip_ms"]]+rows)
times=sorted(r[-1] for r in rows)
stats=dict(n=len(rows),correct=sum(r[1]==r[3] for r in rows),
           mismatches=sum(r[2]!=r[3] for r in rows),
           p50_ms=times[len(times)//2],p95_ms=times[math.ceil(.95*len(times))-1])
print(stats)
(base/"hardware.json").write_text(json.dumps(stats,indent=2))
if stats["mismatches"]: sys.exit("Обнаружены расхождения с INT8")
