"""Run from repository root. Output is conditioned on the ten allowed next tokens."""
import json, time, hashlib
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
name = "Qwen/Qwen2.5-3B-Instruct"
revision = "aa8e72537993ba99e69dfaafa59ed015b17504d1"
source = Path("data/corpus.json").read_bytes()
rows = json.loads(source)
tok = AutoTokenizer.from_pretrained(name,revision=revision,padding_side="left")
model = AutoModelForCausalLM.from_pretrained(name,revision=revision,dtype=torch.bfloat16).eval().cuda()
symbols = [tok.encode(str(i),add_special_tokens=False) for i in range(10)]
assert all(len(s)==1 for s in symbols)
ids = torch.tensor([s[0] for s in symbols],device="cuda")
prompt = ("Ответь ровно одной арабской цифрой. Какую цифру от 1 до 9 хочет увидеть пользователь? "
          "Если это вопрос, реши его. Если подходящей цифры нет или нужно очистить экран, ответь 0. "
          "Примеры: «тройку» → 3, «две» → 2, «сколько ног у паука» → 8, «привет» → 0.")
def encode(row):
    return tok.apply_chat_template([dict(role="system",content=prompt),dict(role="user",content=row["text"])],
                                   tokenize=False,add_generation_prompt=True)
@torch.inference_mode()
def run(batch):
    x = tok([encode(r) for r in batch],return_tensors="pt",padding=True).to("cuda")
    logits = model(**x,use_cache=False,logits_to_keep=1).logits[:,0,:]
    return logits.index_select(1,ids).float().cpu().numpy()

tests = [r for r in rows if r["split"]=="test"]
for r in tests[:8]:
    run([r])
torch.cuda.synchronize()
torch.cuda.reset_peak_memory_stats()
latencies = []
single = []
for r in tests:
    start = time.perf_counter()
    single.append(run([r])[0])
    latencies.append((time.perf_counter()-start)*1000)
stats = dict(model=name,revision=revision,params=sum(p.numel() for p in model.parameters()),
             gpu=torch.cuda.get_device_name(),peak_allocated=torch.cuda.max_memory_allocated(),
             weights_bytes=sum(p.numel()*p.element_size() for p in model.parameters()),
             ms_p50_p95=np.percentile(latencies,[50,95]).tolist(),
             sha256=hashlib.sha256(source).hexdigest())
print(stats,flush=True)
logits = np.concatenate([run(rows[i:i+32]) for i in range(0,len(rows),32)])
logits[[i for i,r in enumerate(rows) if r["split"]=="test"]] = np.array(single)
for split in ["train","val","test","challenge"]:
    print(split,np.mean([l.argmax()==r["y"] for r,l in zip(rows,logits) if r["split"]==split]))
np.save("data/logits.npy",logits)
Path("results/teacher.json").write_text(json.dumps(stats,indent=2))
np.savetxt("results/teacher_ms.csv",latencies,fmt="%.5f")
