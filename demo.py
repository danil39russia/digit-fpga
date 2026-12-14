"""USB console. The default mode never imports the weights or predicts locally."""
import argparse
import glob
import os
import select
import sys
import time
from pathlib import Path
from protocol import encode

EXAMPLES = ["Покажи единичку", "Сколько колёс у велосипеда?", "Сколько сторон у треугольника?",
            "Сколько лап у кошки?", "Выведи пятёрку", "Сколько граней у куба?",
            "Сколько цветов в радуге?", "Сколько ног у паука?", "Поставь девять", "Очисти экран"]

def show_help(command):
    """Local help is separate from the byte stream and from inference."""
    guide = (Path(__file__).parent / "КОМАНДЫ.txt").read_text(encoding="utf-8")
    if command == "/list":
        print(guide)
    elif command in {f"/{n}" for n in range(1,10)}:
        print(next(block for block in guide.split("\n\n") if block.startswith(command[1]+"\n")))
    else:
        for block in guide.split("\n\n"):
            lines = block.splitlines()
            if lines and lines[0].isdigit():
                print(f"  {lines[0]}   {lines[1]:<21} {lines[3]}")
        print("  Очисти экран    /1 … /9 — варианты    /list — все фразы    /q — выход")

def find_port():
    if os.name=="nt":
        from serial.tools.list_ports import comports
        candidates = [p.device for p in comports() if p.vid==0x1a86 and p.pid==0x7523]
    else:
        candidates = sorted({p for pattern in ["/dev/cu.usbserial*", "/dev/cu.wchusbserial*",
                                                "/dev/cu.CH34*", "/dev/ttyUSB*"]
                             for p in glob.glob(pattern)})
    if len(candidates)!=1:
        raise OSError("Укажи --port вручную. Найдено портов CH340/USB Serial: "+str(candidates))
    return candidates[0]

class Link:
    def __init__(self, path):
        if os.name=="nt":
            import serial
            self.port = serial.Serial(path,115200,timeout=1,write_timeout=1)
            self.port.reset_input_buffer()
        else:
            import termios as t
            import tty
            fd = os.open(path,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
            self.fd = fd
            try:
                self.saved = t.tcgetattr(fd)
                tty.setraw(fd)
                attr = t.tcgetattr(fd)
                attr[4] = attr[5] = t.B115200
                attr[2] = t.CLOCAL | t.CREAD | t.CS8
                t.tcsetattr(fd,t.TCSANOW,attr)
                t.tcflush(fd,t.TCIFLUSH)
                os.set_blocking(fd,True)
            except Exception:
                os.close(fd)
                raise

    def close(self):
        if os.name=="nt":
            self.port.close()
        else:
            import termios as t
            try:
                t.tcsetattr(self.fd,t.TCSANOW,self.saved)
            finally:
                os.close(self.fd)

    def send(self,text):
        packet = encode(text)
        start = time.perf_counter()
        if os.name=="nt":
            self.port.write(packet)
            reply = self.port.read(1)
        else:
            sent=0
            while sent<len(packet):
                k=os.write(self.fd,packet[sent:])
                if not k:
                    raise OSError("Ошибка записи UART")
                sent+=k
            reply = os.read(self.fd,1) if select.select([self.fd],[],[],1)[0] else b""
        ms = (time.perf_counter()-start)*1000
        if not reply or reply not in b"0123456789":
            raise OSError(f"Нет корректного ответа FPGA ({reply!r}). Проверь J2, прошивку и порт.")
        return int(reply),ms

def main():
    parser = argparse.ArgumentParser(description="Русские команды для EPI-MiniCY4")
    parser.add_argument("--port",help="COM3 или /dev/cu.usbserial-…")
    parser.add_argument("--offline",action="store_true",help="Эмуляция на CPU без подключения к плате")
    parser.add_argument("--examples",action="store_true",help="Последовательно показать 1–9 и очистить табло")
    parser.add_argument("phrase",nargs="*",help="Одна команда, если не нужен диалог")
    args = parser.parse_args()
    link=None
    if args.offline:
        from reference import predict,weights
        table = weights()
        print("ЭМУЛЯЦИЯ  ·  Python INT8  ·  без FPGA")
    else:
        path=args.port or find_port()
        link=Link(path)
        print(f"FPGA  ·  {path}  ·  115200 бод  ·  ответ по UART")
    def run(text):
        if link:
            y,ms = link.send(text)
            info = f"FPGA  ·  {ms:.2f} мс туда и обратно"
        else:
            y,_ = predict(text,table)
            info = "эмуляция"
        print("   "+(" ".join([str(y)]*6) if y else "экран погашен")+"    "+info)
        return y
    try:
        if args.examples:
            for i,text in enumerate(EXAMPLES,1):
                print("› "+text)
                if run(text)!=i%10:
                    raise RuntimeError("Ответ отличается от проверочного примера")
                if link: time.sleep(1.5)
        elif args.phrase:
            run(" ".join(args.phrase))
        else:
            print("Введи фразу и нажми Enter.   /help — подсказки    /q — выход")
            while True:
                text=input("› ").strip()
                if text in ("/q","/exit"): break
                if not text: continue
                if text.startswith("/"):
                    show_help(text.lower())
                    continue
                try: run(text)
                except ValueError as e: print(e)
    finally:
        if link: link.close()
if __name__=="__main__":
    try: main()
    except (KeyboardInterrupt,EOFError): print()
    except (OSError,ValueError,RuntimeError,ImportError) as e:
        sys.exit(str(e))
