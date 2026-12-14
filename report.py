"""Render the submitted report using measured artifacts. Requires reportlab and Segoe UI."""
import json, csv, os, math
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.lib.pagesizes import A4
os.chdir(Path(__file__).parent)
fonts=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
for face,file in zip(("R","B","M"),("segoeui.ttf","segoeuib.ttf","consola.ttf")):
    fm.registerFont(TTFont(face,str(fonts/file)))
out=Path("output/pdf")
out.mkdir(parents=True,exist_ok=True)
c=Canvas(str(out/"digit-fpga.pdf"),pagesize=A4)
c.setTitle("От Qwen до 20 КиБ | Дистилляция команд для Cyclone IV")
W,H=A4
ink="#132945"
muted="#445B71"
teal="#00685F"
mint="#E1F5EF"
pale="#EFF3F7"
red="#A43F26"
white="#FFFFFF"
def box(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def text(x,y,s,size=11,face="R",color=ink,right=False):
    c.setFillColor(HexColor(color))
    c.setFont(face,size)
    assert fm.stringWidth(s,face,size)<(x-28 if right else W-28-x),s
    (c.drawRightString if right else c.drawString)(x,H-y,s)
def para(y,s,x=42,w=510,size=11.2,lead=16,color=ink):
    for line in simpleSplit(s,"R",size,w):
        text(x,y,line,size,"R",color)
        y+=lead
    return y
def head(n,section,title):
    box(42,32,28,5,teal)
    text(42,58,"НИУ ВШЭ    /    ДИСТИЛЛЯЦИЯ И УСКОРЕНИЕ МОДЕЛЕЙ    /    ДЗ 3",9,"B",teal)
    text(553,58,section,9,"B",muted,True)
    text(42,103,title,26,"B")
    box(42,789,511,.7,"#CED9E2")
    text(42,808,"Qwen2.5-3B-Instruct     /     Cyclone IV E     /     EP4CE6F17C8",9,"M",muted)
    text(553,808,f"0{n}   /   04",10,"B",teal,True)
def title(y,s):
    text(42,y,s,15,"B")
def table(y,items,cols,special=(),h=27,sz=10):
    for j,row in enumerate(items):
        bg=ink if j==0 else mint if j in special else pale if j%2 else white
        box(42,y,511,h,bg)
        for k,entry in enumerate(row):
            font="B" if j==0 or j in special else "R"
            color=white if not j else teal if j in special else ink
            assert fm.stringWidth(entry,font,sz) < ((cols+[553])[k+1]-cols[k]-9),entry
            text(cols[k]+7,y+h/2+3.5,entry,sz,font,color)
        y+=h
    return y
def note(y,heading,s,h=83):
    box(42,y,511,h,mint)
    box(42,y,3,h,teal)
    text(55,y+20,heading,11,"B",teal)
    assert para(y+38,s,55,484,10.6,14)<=y+h+8
def pct(x):
    return f"{100*x[0]/x[1]:.2f}".replace(".",",")+" %"
def val(x,n=2):
    return f"{x:.{n}f}".replace(".",",")
def read(name): return json.loads(Path("results/"+name+".json").read_bytes())
scores=read("scores")
m=scores["metrics"]
teacher=read("teacher")
hardware=read("hardware")
wire=list(csv.DictReader(open("results/rtl_wire.csv")))
assert len(wire)==395 and all(r["int8"]==r["actual"] for r in wire)
def ms(field,p):
    return val(sorted(int(r[field]) for r in wire)[math.ceil(p*len(wire))-1]/1e6,3)
fitted=Path("results/digit.fit.summary").exists()
head(1,"ПОСТАНОВКА","Как уместить команду в 20 КиБ")
para(134,"На вопрос «Сколько ног у паука?» плата вернула 8 и зажгла эту цифру на всех шести разрядах. Компьютер передаёт текст, FPGA сама выбирает ответ и обновляет индикатор. Прототип проверен на Windows, для показа подготовлен клиент macOS.")
box(42,198,511,113,ink)
text(58,222,"РЕЗУЛЬТАТ  /  INT8",9,"B","#9AEEE0")
for col,value,label in [(58,"20 КиБ","веса ученика"),(211,pct(m["INT8"]["test"]),"точность на 395 фразах"),(393,val(hardware["p95_ms"],3)+" мс","p95 через USB на плате")]:
    text(col,261,value,23,"B",white)
    text(col,286,label,10,"R","#D4E1F1")
title(347,"Что именно переносится на FPGA")
para(372,"Сохраняется одна функция языковой модели — выбор ответа из десяти вариантов. Классы 1–9 зажигают цифру, класс 0 гасит экран. Ученик не генерирует текст. Он распознаёт команды и знакомые факты по коротким фрагментам слов.")
title(452,"Измеримые требования к прототипу")
table(469,[["Показатель","Цель","Проверка"],["Веса без внешней памяти","до 24 КиБ","20 КиБ, выполнено"],["Блоки памяти под веса","до 24 из 30","20 M9K по Quartus"],["Точность на тесте","от 95 % и потери ≤ 2 п. п.","96,20 %, выше Qwen"],["Команда до 96 символов","один запрос за раз","сброс при переполнении"],["От отправки до ответа, p95","до 20 мс на USB",val(hardware["p95_ms"],3)+" мс на Windows"]],[42,221,387],h=28,sz=9.8)
para(662,"Порог 20 мс оставляет запас на USB при ручном вводе до пяти команд в секунду. Бюджет 24 КиБ оставляет минимум шесть блоков M9K для расширения. У EP4CE6 есть 6 272 логических элемента и 270 Кбит встроенной памяти.")
note(718,"Главный барьер — ёмкость памяти","Даже 4 бита на параметр Qwen требуют около 1,54 ГБ без шкал. Весь кристалл даёт 34 560 байт M9K. Одной квантизации исходной LLM недостаточно.",59)
c.showPage()
head(2,"СТРАТЕГИЯ","Что получает ученик от Qwen")
title(143,"01   Зафиксировать исходную задачу")
para(167,"Учитель Qwen2.5-3B-Instruct содержит 3 085 938 688 параметров. У него 36 блоков Transformer, ширина 2 048, 16 голов внимания и 2 головы KV. В BF16 один набор весов занимает 6 171 877 376 байт. На каждую короткую команду приходится проход через все блоки, а в FPGA даже веса одного полного слоя не поместятся.")
para(251,"Для честного сравнения Qwen тоже выбирает из 0–9. После системной инструкции и фразы берём логиты десяти цифровых токенов на первой позиции ответа. Обучение использует их распределение, а точность считаем по независимым меткам.")
title(322,"02   Сжать задачу до суммы весов")
para(347,"Mac переводит текст в нижний регистр, заменяет «ё» на «е», нормализует пробелы, кодирует в CP1251 и добавляет LF. На плате для каждого байта формируется тройка a, b, c. Пробел и LF дают c = 0 и сбрасывают историю слова.")
box(42,398,511,47,pale)
text(55,427,"h = (521a + 67b + 13c) mod 2048     score[k] += W[h, k]",12.5,"M",teal)
para(470,"Одна строка ROM даёт сразу 10 весов. Десять сумматоров работают параллельно, затем схема выбирает максимум. В худшем случае 97 × 127 = 12 319, поэтому для суммы достаточно знаковых 16 бит. Хеширование экономит память ценой коллизий.")
title(549,"03   Отфильтровать ошибки и округлить веса")
para(574,"Если лучший ответ Qwen неверен на обучающей фразе, заменяем мягкую цель q правильной меткой. Иначе q = softmax(logits / 2). Функция потерь — 0,75 CE + 0,25 × 4 KL(q || softmax(score / 2)) + 0,000002 × сумма квадратов весов.")
para(643,"Adam с шагом 0,06 видит весь train за один шаг. Лимит — 300 эпох. Каждые 10 эпох выбираем минимум ошибок на валидации, при равенстве — меньшую CE. Итоговая эпоха 300. Для INT8 умножаем веса на 127 / max|W| и округляем.")
note(711,"Почему не нужен полноценный процессор","Весам FP32 нужно 80 КиБ. INT8 даёт 20 КиБ без изменения точности на тесте. Общая положительная шкала сохраняет порядок оценок до округления.",65)
c.showPage()
head(3,"ЭКСПЕРИМЕНТ","Как меняется точность")
para(135,"Синтетический корпус содержит 2 716 фраз. На обучение отведено 1 892, на валидацию 87, на разработку 332, на финальный тест 395. Ещё 10 примеров проверяют границы задачи. В тесте новые шаблоны, но знакомые названия чисел и те же 27 фактов.")
items=[["Модель","Валидация","Верно","Тест","Новые задачи"]]
for label,key in [("Qwen BF16","Qwen"),("Только метки","hard"),("Только Qwen","soft_only"),("Смесь без фильтра","mixed"),("С фильтром, FP32","KD"),("С фильтром, INT4","INT4"),("С фильтром, INT8","INT8")]:
    d=m[key]
    items.append([label,str(d["val"][0])+" / 87",str(d["test"][0])+" / 395",pct(d["test"]),str(d["challenge"][0])+" / 10"])
table(204,items,[42,195,286,369,449],special=(7,),h=27)
title(454,"Все 15 ошибок ученика — пропуски команды")
table(471,[["Набор","Qwen","INT8","Что проверяли"],["Цифры","293 / 315","300 / 315","разные формы слов и просьб"],["Факты","35 / 54","54 / 54","вопросы о знакомых объектах"],["Очистка и отказ","24 / 26","26 / 26","отдельные отрицательные фразы"]],[42,166,247,331],h=25)
para(595,"На «Давай-ка выведем три на экран» ученик гасит табло. Длинные вводные слова меняют сумму весов. В диагностике «три плюс два» даёт 2, а отрицание «покажи не восемь а девять» даёт 8. Для новых смыслов 2 из 10 против 5 у Qwen.")
note(668,"Роль дистилляции ограничена","Фильтр поднял результат смеси с 362 до 380 ответов. Модель на метках дала 382. Дистилляция выиграла на валидации, но её преимущество над обычным обучением на тесте не подтверждено. Основной выигрыш в памяти даёт специализация.",86)
c.showPage()
head(4,"ИНЖЕНЕРНЫЙ ВЫВОД","Где заканчивается измерение")
table(131,[["Метрика","Qwen на RTX 5080","Ученик на Cyclone IV E"],["Веса","6 171 877 376 Б","20 480 Б"],["Память при работе","6 306 735 616 Б CUDA","20 M9K и регистры¹"],["Точность","89,11 %","96,20 %"],["Медиана","39,42 мс",val(hardware["p50_ms"],3)+" мс через USB"],["p95","60,91 мс",val(hardware["p95_ms"],3)+" мс через USB"]],[42,190,360],h=25)
para(303,"¹ CUDA — пик памяти тензоров PyTorch. Quartus Lite 21.1.1 занял 582 из 6 272 логических элементов и 20 из 30 M9K. При 50 МГц запас по setup равен 7,63 нс, по hold — 0,15 нс. Размер весов уменьшился в 301 361 раз.",size=10.4,lead=14,color=muted)
title(378,"Как проверялись задержка и корректность")
para(402,"Qwen измерен на 395 фразах по одной после 8 прогревов, от токенизации до возврата логитов на CPU. На Windows измерен интервал от записи готовых байтов в COM4 до чтения ответа. Он включает ОС, USB и UART при 115 200 бод. Нормализация текста и свечение табло в замер не входят. Границы измерений различаются.")
para(486,"На 2 722 входах Icarus Verilog воспроизвёл все 10 оценок и решение Python. В симуляции UART без USB p95 равен 3,555 мс. После приёма LF решение готово через 12 тактов, или 0,24 мкс при 50 МГц. Задержку определяет обмен данными.")
status=f"На плате совпали {hardware['n']-hardware['mismatches']} из {hardware['n']} решений INT8. Пороги по памяти, качеству и p95 на Windows выполнены. Задержка на Mac пока не измерена."
note(545,"Статус проверки",status,65)
title(641,"Где это решение оправдано")
para(665,"Встроенное табло выигрывает от автономной работы и фиксированной памяти. Для десяти точных команд проще словарь. Для свободного диалога нужна большая модель. Перед внедрением нужны живые фразы от разных людей, контроль ложных срабатываний и повторные замеры под нагрузкой.")
links=[("Архитектура Qwen","https://huggingface.co/Qwen/Qwen2.5-3B-Instruct"),("Дистилляция","https://arxiv.org/abs/1503.02531"),("Cyclone IV","https://docs.altera.com/api/khub/documents/WUnE5wNXdXB09oRM~1MRpw/content"),("Выводы платы","https://github.com/verilog-meetup/basics-graphics-music/tree/main/boards/emooc_cc")]
for x,(label,url) in zip([42,188,316,428],links):
    text(x,763,label,10,"B",teal)
    c.linkURL(url,(x,H-769,x+108,H-748),relative=0)
c.save()
