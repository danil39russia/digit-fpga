"""Test the packaged shell startup on Unix using a stub programmer and pseudo-TTY."""
import tempfile,subprocess,os,pty,threading,zipfile
from pathlib import Path
from protocol import encode
with tempfile.TemporaryDirectory() as work:
    with zipfile.ZipFile("../Digit-Mac-M2.zip") as z:
        assert z.getinfo("Digit-Mac-M2/Start.command").external_attr >> 16 == 0o100755
        z.extractall(work)
    folder=Path(work)/"Digit-Mac-M2"
    fake=Path(work)/"openFPGALoader"
    fake.write_text("""#!/bin/sh
case "$*" in
  "-c usb-blaster --detect -v") echo "idcode 0x020f10dd" ;;
  "-c usb-blaster -m firmware/digit.svf") test -s firmware/digit.svf ;;
  *) exit 3 ;;
esac
""")
    fake.chmod(0o755)
    env=dict(os.environ,PATH=work+":"+os.environ["PATH"])
    master,slave=pty.openpty()
    phrase="Сколько ног у паука?"
    def peer():
        packet=b""
        while not packet.endswith(b"\n"):
            packet+=os.read(master,1)
        assert packet==encode(phrase)
        os.write(master,b"8")
    t=threading.Thread(target=peer,daemon=True)
    t.start()
    reply=subprocess.check_output(["bash","Start.command","--port",os.ttyname(slave),phrase],
                                  cwd=folder,env=env,timeout=10)
    assert b"8 8 8 8 8 8" in reply
    os.close(slave)
    os.close(master)
    print("PASS archive, startup, SVF hash, JTAG stub, PTY command. No hardware.")
