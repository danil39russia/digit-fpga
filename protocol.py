"""Common wire format. Only orthographic normalization, no inference."""
import re
def encode(text):
    text = text.lower().replace("ё","е")
    text = re.sub("[^а-яa-z0-9]+"," ",text).strip()
    if not text or len(text)>96:
        raise ValueError("Нужно от 1 до 96 символов после нормализации.")
    return text.encode("cp1251") + b"\n"
