"""Make a Finder-friendly archive with Unix executable permissions."""
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from pathlib import Path
import os,hashlib
root=Path(__file__).resolve().parents[1]
os.chdir(root)
dest=root.parent/"Digit-Mac-M2.zip"
files=["Start.command","MAC.txt","mac.sh","demo.py","reference.py","protocol.py",
       "firmware/digit.svf","results/svf.sha256","rtl/weights.hex","bench_board.py","results/predictions.csv"]
files.append("КОМАНДЫ.txt")
files.append("output/slides/FPGA-20KiB-v2.pptx")
assert hashlib.sha256(Path(files[6]).read_bytes()).hexdigest()==Path(files[7]).read_text().split()[0]
with ZipFile(dest,"w") as archive:
    for name in files:
        entry=ZipInfo.from_file(name,"Digit-Mac-M2/"+name)
        entry.create_system=3
        entry.external_attr=(0o100755 if name.endswith((".command",".sh")) else 0o100644)<<16
        archive.writestr(entry,Path(name).read_bytes(),compress_type=ZIP_DEFLATED)
with ZipFile(dest) as archive:
    assert archive.testzip() is None
print(dest,dest.stat().st_size)
