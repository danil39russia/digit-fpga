"""Run from repository root via python -m tests.vectors."""
from pathlib import Path
import json
from protocol import encode
from reference import weights,predict
table = weights()
rows = json.loads(Path("data/corpus.json").read_bytes())
rows += [{"text":x} for x in ["ЩЁЛКНИ ПЯТЁРКУ", "1"*96, "ш"*96, "Ё", "9", "2"]]
with open("tests/input.txt","w") as f:
    for row in rows:
        s = row["text"]
        digit,scores = predict(s,table)
        frame = encode(s)
        print(len(frame),*frame,digit,*scores,file=f)
with open("tests/test_frames.txt","w") as f:
    for row in rows:
        if row.get("split")=="test":
            packet = encode(row["text"])
            print(len(packet),*packet,predict(row["text"],table)[0],row["y"],file=f)
