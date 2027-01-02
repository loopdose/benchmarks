import re
from extract import clean, FORMS, CUSTOMER, VAT, extract as extract_v1  # unchanged v1 rules

DATE_RE = (r"\d{4}-\d{2}-\d{2}|\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{1,2}\s+de\s+[a-zç]+\s+de\s+\d{4}"
           r"|\d{1,2}\s+[A-Za-zé]+\s+\d{4}|[A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{4}\s\d{2}\s\d{2}")
DATE = re.compile(r"^(?:" + DATE_RE + r")$", re.I)
AMOUNT = re.compile(r"^(?:EUR|€)?\s*-?\d[\d.,\u202f ]*\d\s*(?:€|EUR)?$", re.I)
NUMVAL = re.compile(r"^[A-Z]{0,4}[ -]?[A-Z0-9][A-Z0-9/\-. ]{1,18}$", re.I)

# Label vocab, six languages. Order matters: distractors are checked first.
OTHER = re.compile(
    r"(entrega|vencim|servicio|pedido|cliente|client|kunde|kunden|bestell|auftrag|liefer|leistung|f[aä]llig|zahlbar|"
    r"livraison|prestation|[ée]ch[ée]ance|commande|consegna|scadenza|ddt|ordine|encomenda|prest|delivery|due|service|"
    r"account|po\b|order|your|customer|codice|cod\.|code)", re.I)
NUM_LABEL = re.compile(
    r"^(?:(?:invoice|tax\s*invoice)\s*(?:no\.?|number|#)|factura\s*n[ºo°.]?|n[ºo°.]?\s*(?:de\s*)?factura|n[úu]mero(?:\s*de\s*factura)?|"
    r"rechnungs?\s*-?\s*(?:nr\.?|nummer)|rechnung\s*nr\.?|n[°º]\s*de\s*facture|facture\s*n[°º]|num[ée]ro|"
    r"(?:numero\s*)?fattura\s*n\.?|numero\s*fattura|n\.\s*documento|fatura\s*n\.?[º°]?|n\.?[º°]\s*fatura|documento|"
    r"n[º°o]\.?|№|invoice\s*#|invoice\s*no\.?)\s*[:.]?\s*", re.I)
DATE_LABEL = re.compile(
    r"^(?:invoice\s*date|issue\s*date|date|fecha(?:\s*(?:de\s*)?(?:emisi[oó]n|factura))?|rechnungsdatum|datum|"
    r"date\s*(?:de\s*facture|d'[ée]mission)|data(?:\s*(?:fattura|documento|de\s*emiss[aã]o))?)\s*[:.]?\s*", re.I)
FINAL_TOTAL = re.compile(
    r"^(?:total\s*factura|invoice\s*total|total\s*due|rechnungsbetrag|gesamtbetrag|summe\s*brutto|total\s*ttc|"
    r"net\s*[àa]\s*payer|montant\s*ttc|totale\s*(?:documento|fattura)|total\s*a\s*pagar|total\s*\(eur\)|total)\b", re.I)
NOT_FINAL = re.compile(r"(\bht\b|il[íi]quido|l[íi]quido|subtotal|netto|imponib|base)", re.I)


def label_kind(ln):
    """Return ('num'|'date'|'other'|None, rest_of_line) for a line."""
    head = ln.split(":")[0] if ":" in ln else ln
    if len(head) > 40:
        return None, ln
    if OTHER.search(head) and not re.search(r"factura|facture|fattura|fatura|rechnung|invoice", head, re.I) \
            or re.search(r"(entrega|vencim|servicio|pedido|cliente|liefer|leistung|f[aä]llig|livraison|prestation|"
                         r"[ée]ch[ée]ance|consegna|scadenza|vencimento|prest|delivery|due|kunden)", head, re.I):
        return "other", ln[len(head):].lstrip(": ")
    m = NUM_LABEL.match(ln)
    if m and len(m.group(0).strip()) >= 2:
        return "num", ln[m.end():].strip()
    m = DATE_LABEL.match(ln)
    if m:
        return "date", ln[m.end():].strip()
    return None, ln


def ok(kind, v):
    if not v:
        return False
    if kind == "date":
        return bool(DATE.match(v))
    if kind == "num":
        return bool(NUMVAL.match(v)) and re.search(r"\d", v) and not DATE.match(v) and not AMOUNT.match(v.replace(" ", "")) \
            or bool(re.match(r"^[A-Z]{1,4}[ -]?\d", v, re.I) and NUMVAL.match(v))
    return True


def fields_by_layout(lines):
    found = {}
    i, n = 0, len(lines)
    while i < n:
        kind, rest = label_kind(lines[i])
        if kind is None:
            i += 1
            continue
        # Run of consecutive labels (a table header), then the same number of values.
        run = [(kind, rest)]
        j = i + 1
        while j < n and label_kind(lines[j])[0] is not None and not run[-1][1]:
            run.append(label_kind(lines[j]))
            j += 1
        if len(run) >= 2 and all(not r for _, r in run):
            vals = lines[j:j + len(run)]
            if len(vals) == len(run):
                for (k, _), v in zip(run, vals):
                    if k in ("num", "date") and k not in found and ok(k, v):
                        found[k] = v
                i = j + len(run)
                continue
        # Single label: value on the same line, else on the next line.
        if kind in ("num", "date") and kind not in found:
            if ok(kind, rest):
                found[kind] = rest
            elif not rest and i + 1 < n and ok(kind, lines[i + 1]):
                found[kind] = lines[i + 1]
        i += 1
    return found


def find_total(lines):
    for i, ln in enumerate(lines):
        if FINAL_TOTAL.match(ln) and not NOT_FINAL.search(ln):
            m = re.search(r"(?:EUR|€)?\s*(-?\d[\d.,\u202f ]*\d)\s*(?:€|EUR)?\s*$", ln)
            if m and m.start() > 4:
                return m.group(1).replace(" ", "").replace("\u202f", "")
            # Run of labels containing this one, then the next run of amounts.
            a = i
            while a > 0 and not is_amount(lines[a - 1]):
                a -= 1
            b = i
            while b + 1 < len(lines) and not is_amount(lines[b + 1]):
                b += 1
            labels = [x for x in lines[a:b + 1] if not STAMP.fullmatch(x)]
            amts = []
            for x in lines[b + 1:]:
                if not is_amount(x):
                    break
                amts.append(x)
            if not amts or ln not in labels:
                continue
            k = labels.index(ln) + max(0, len(amts) - len(labels))
            if k < len(amts):
                return re.sub(r"[€A-Za-z\s\u202f]", "", strip_stamp(amts[k]))
    return None


STAMP = re.compile(r"(PAGADO|PAID|BEZAHLT|PAY[ÉE]|PAGATO|PAGO)", re.I)


def strip_stamp(x):
    return STAMP.sub("", x).strip()


def is_amount(x):
    return bool(AMOUNT.match(strip_stamp(x)))


def extract(text):
    out = {}
    lines = [clean(x) for x in text.splitlines() if clean(x)]
    for i, ln in enumerate(lines[:25]):
        if FORMS.search(ln) and not any(CUSTOMER.search(p) for p in lines[max(0, i - 2):i + 1]):
            out["supplier"] = ln
            break
    for ln in lines:
        m = VAT.search(ln.upper())
        if m and not CUSTOMER.search(ln):
            out["vat_id"] = m.group(1) + m.group(2)
            break
    f = fields_by_layout(lines)
    v1 = extract_v1(text)
    if "num" in f:
        out["invoice_number"] = f["num"]
    elif "invoice_number" in v1:
        out["invoice_number"] = v1["invoice_number"]
    if "date" in f:
        out["invoice_date"] = f["date"]
    elif "invoice_date" in v1:
        out["invoice_date"] = v1["invoice_date"]
    t = find_total(lines)
    if t:
        out["total"] = t
    return out

