"""Bit-exact reference for tests and explicitly offline demos."""
from pathlib import Path
from protocol import encode

def features(packet):
    a = b = 0
    for ch in packet:
        c = 0 if ch in (10,32) else ch
        yield (521*a+67*b+13*c) & 2047
        a,b = (b,c) if c else (0,0)

def weights():
    rows = (Path(__file__).parent/"rtl"/"weights.hex").read_text().splitlines()
    assert len(rows)==2048
    return [list(int.from_bytes(bytes([x]),"little",signed=True)
                 for x in bytes.fromhex(row)[::-1]) for row in rows]

def predict(text,table):
    score = [0]*10
    for idx in features(encode(text)):
        score = [v+w for v,w in zip(score,table[idx])]
    return max(range(10),key=score.__getitem__),score
