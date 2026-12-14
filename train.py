"""Train full-batch students with and without soft supervision, export the KD model."""
import json, hashlib, csv
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from protocol import encode
from reference import features, predict, weights

torch.set_num_threads(4)
torch.manual_seed(42)
source = Path("data/corpus.json").read_bytes()
assert json.loads(Path("results/teacher.json").read_text())["sha256"] == hashlib.sha256(source).hexdigest()
rows = json.loads(source)
teacher = torch.tensor(np.load("data/logits.npy"))
x = torch.zeros(len(rows),2048)
for i,r in enumerate(rows):
    for j in features(encode(r["text"])):
        x[i,j] += 1
y = torch.tensor([r["y"] for r in rows])
split = np.array([r["split"] for r in rows])
train = split=="train"
val = split=="val"
test = split=="test"
groups = np.array([r["group"] for r in rows])
report = {}
columns = {}
def measure(name, logits):
    p = logits.argmax(1)
    columns[name] = p.tolist()
    correct = (p==y).numpy()
    masks = {"train":train,"val":val,"dev":split=="dev","test":test,"challenge":split=="challenge"}
    masks.update({g:test & (groups==g) for g in ["digit","fact","reject"]})
    report[name] = {k:[int(correct[m].sum()),int(m.sum())] for k,m in masks.items()}
    print(name,report[name])

def fit(alpha, T=2.0, gate=False):
    w = torch.zeros(2048,10,requires_grad=True)
    opt = torch.optim.Adam([w],lr=.06)
    xt,yt = x[train],y[train]
    soft = F.softmax(teacher[train]/T,dim=1)
    if gate:
        soft = torch.where((soft.argmax(1)==yt)[:,None], soft, F.one_hot(yt,10).float())
    best = None
    for epoch in range(1,301):
        opt.zero_grad()
        out = xt @ w
        kd = F.kl_div(F.log_softmax(out/T,dim=1),soft,reduction="batchmean")*T*T
        loss = (1-alpha)*F.cross_entropy(out,yt)+alpha*kd+2e-6*w.square().sum()
        loss.backward()
        opt.step()
        if epoch%10==0:
            with torch.no_grad():
                scores = x[val] @ w
                key = (int((scores.argmax(1)!=y[val]).sum()),F.cross_entropy(scores,y[val]).item())
                if best is None or key < best[0]:
                    best = (key,epoch,w.detach().clone())
    print("selected",alpha,best[:2])
    return best[1:]

measure("Qwen",teacher)
epochs = {}
for name,alpha in [("hard",0.),("soft_only",1.),("mixed",0.25),("KD",0.25)]:
    epoch,w = fit(alpha,gate=(name=="KD"))
    epochs[name] = epoch
    measure(name,x@w)
for bits in [4,8]:
    scale = ((1<<(bits-1))-1)/float(w.abs().max())
    q = (w*scale).round().int()
    measure("INT"+str(bits),x@q.float())
Path("rtl/weights.hex").write_text("".join(bytes(int(a)&255 for a in row[::-1]).hex()+"\n"
                                             for row in q.tolist()),encoding="ascii",newline="\n")
table = weights()
for r,expected in zip(rows,(x@q.float()).int().tolist()):
    assert predict(r["text"],table)[1]==expected
Path("results/scores.json").write_text(json.dumps(dict(metrics=report,epochs=epochs,scale=scale),indent=2))
with open("results/predictions.csv","w",encoding="utf-8-sig",newline="") as f:
    writer = csv.writer(f)
    writer.writerow([*rows[0],*columns,"bytes_with_LF"])
    for i,r in enumerate(rows):
        writer.writerow([*r.values(),*(a[i] for a in columns.values()),len(encode(r["text"]))])
