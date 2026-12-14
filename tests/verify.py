"""Check Quartus placement, inferred ROM, bitstreams and simulation against the model."""
import csv,hashlib,re,json
from pathlib import Path
from reference import weights,predict
for line in Path("results/firmware.sha256").read_text().splitlines():
    sha,name=line.split()
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==sha
rom=Path("rtl/weights.hex").read_text().splitlines()
mif=re.findall(r"(\d+)\s*:\s*([01]{80});",Path("results/weights.mif").read_text())
assert len(mif)==len(rom)==len(set(i for i,_ in mif))==2048
assert all(int(v,2)==int(rom[int(i)],16) for i,v in mif)
pins=Path("results/digit.pin").read_text(encoding="latin1")
locs=re.findall(r"^set_location_assignment PIN_(\w+) -to (\S+)",Path("digit.qsf").read_text(),re.M)
assert len(locs)==18
for pin,port in locs:
    assert re.search("^"+re.escape(port)+r"\s*:\s*"+pin+r"\s*:",pins,re.M),port
assert min(float(x) for x in re.findall("Slack : ([-.0-9]+)",Path("results/digit.sta.summary").read_text()))>0
result=Path("results")
truth=[r for r in json.loads(Path("data/corpus.json").read_bytes()) if r["split"]=="test"]
wire=list(csv.DictReader((result/"rtl_wire.csv").open()))
assert len(wire)==len(truth)==395
w=weights()
for item,r in zip(truth,wire):
    assert item["y"]==int(r["label"])
    assert predict(item["text"],w)[0]==int(r["int8"])==int(r["actual"])
assert sum(r["actual"]==r["label"] for r in wire)==380
print("PASS firmware hashes, 2048 ROM rows, 18 pin assignments, timing and 395 UART results")
hw=list(csv.DictReader((result/"hardware.csv").open(encoding="utf-8-sig")))
stats=json.loads((result/"hardware.json").read_bytes())
assert len(hw)==stats["n"]==395
for item,r in zip(truth,hw):
    assert item["text"]==r["text"] and item["y"]==int(r["label"])
    assert predict(item["text"],w)[0]==int(r["int8"])==int(r["fpga"])
times=sorted(float(r["roundtrip_ms"]) for r in hw)
assert times[197]==stats["p50_ms"] and times[375]==stats["p95_ms"]
assert sum(r["fpga"]==r["label"] for r in hw)==stats["correct"]==380
print("PASS hardware recording: 395/395 match INT8, 380/395 match labels")
