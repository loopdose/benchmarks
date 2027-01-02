"""Generate and score 20,000 distinct one-page synthetic digital invoice PDFs locally."""
import os
os.environ["OMP_THREAD_LIMIT"] = "1"
from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
from multiprocessing import Pool
from pathlib import Path
import json
import re
import pymupdf
import tesserocr
from reportlab.pdfgen.canvas import Canvas

N = 20000
DATA = os.environ.get("TESSDATA", "/usr/share/tesseract-ocr/5/tessdata")
FIELDS = ("ref", "date", "amount")


def init():
    global api
    api = tesserocr.PyTessBaseAPI(path=DATA, lang="eng", psm=6, oem=1)


def invoice(i):
    ref = f"INV-{100000 + (i * 7919) % 900000:06d}"
    day = str(date(2024, 1, 1) + timedelta(days=(i * 37) % 731))
    cents = 1000 + (i * 104729) % 900001
    amount = f"{cents // 100}.{cents % 100:02d}"
    layout = i % 4
    font = ["Helvetica", "Courier", "Times-Roman", "Helvetica-Bold"][layout]
    out = BytesIO()
    page = Canvas(out, pagesize=(256, 124), invariant=1, pageCompression=0)
    page.setFont(font, 12)
    header = [f"Invoice  {ref}", f"Date  {day}"]
    if layout >= 2:
        header.reverse()
    lines = header + [f"Service {i % 97 + 1}   Qty 1   {amount}", f"Total  EUR {amount}"]
    for j, line in enumerate(lines):
        x = 14 if layout % 2 == 0 else 242 - page.stringWidth(line, font, 12)
        page.drawString(x, 101 - j * 26, line)
    page.save()
    return out.getvalue(), font, (ref, day, amount)


def parse(s):
    refs = re.findall(r"\bINV\s*[-–]\s*(\d{6})\b", s, re.I)
    dates = re.findall(r"\b(20\d\d-\d\d-\d\d)\b", s)
    amounts = re.findall(r"\bEUR\s+(\d+\.\d{2})\b", s, re.I)
    return ("INV-" + refs[0] if len(refs) == 1 else None,
            dates[0] if len(dates) == 1 else None,
            amounts[0] if len(amounts) == 1 else None)


def measure(i):
    pdf, font, expected = invoice(i)
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        page = doc[0]
        text = parse(page.get_text())
        pix = page.get_pixmap(dpi=180, colorspace=pymupdf.csGRAY, alpha=False)
        api.Clear()
        api.SetImageBytes(pix.samples, pix.width, pix.height, 1, pix.stride)
        api.SetSourceResolution(180)
        ocr = parse(api.GetUTF8Text())
    return dict(id=i, pdf_sha256=sha256(pdf).hexdigest(), layout=font,
                expected=expected, text=text, ocr=ocr, text_pass=text == expected,
                ocr_pass=ocr == expected, total_pass=ocr[2] == expected[2])


if __name__ == "__main__":
    with Pool(int(os.environ.get("WORKERS", "8")), initializer=init) as workers, open("items.jsonl", "w") as out:
        for i, row in enumerate(workers.imap(measure, range(N), chunksize=25), 1):
            print(json.dumps(row), file=out)
            if i % 500 == 0:
                out.flush()
                print(i, flush=True)
    rows = [json.loads(line) for line in Path("items.jsonl").read_text().splitlines()]
    assert len(rows) == len({r["pdf_sha256"] for r in rows}) == len({r["expected"][0] for r in rows}) == N
    print({k: sum(r[k] for r in rows) for k in ("text_pass", "ocr_pass", "total_pass")})
