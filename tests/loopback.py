"""Unix PTY integration test. No physical hardware is involved."""
import os,pty,subprocess,sys,threading
from demo import EXAMPLES
from protocol import encode
from reference import weights,predict
master,slave=pty.openpty()
table=weights()
def device():
    for text in EXAMPLES:
        data=b""
        while not data.endswith(b"\n"): data+=os.read(master,1)
        assert data==encode(text)
        result,_=predict(data.decode("cp1251"),table)
        os.write(master,str(result).encode("ascii"))
t=threading.Thread(target=device,daemon=True)
t.start()
subprocess.run([sys.executable,"demo.py","--port",os.ttyname(slave),"--examples"],
               check=True,timeout=21,stdout=subprocess.DEVNULL)
t.join(1)
assert not t.is_alive()
os.close(slave)
os.close(master)
print("PASS PTY console, 10 examples (simulated serial peer)")
