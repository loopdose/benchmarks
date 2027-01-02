import re

NUM = r"-?\d[\d.,\u202f ]*\d"
NUMBER_LABELS = r"(?:n[ºo°.]?|nr\.?|no\.?|number|#|nummer|numero|número|num\.?)"
INV_NUM = re.compile(
    r"(?:invoice|factura|rechnung(?:s)?|facture|fattura|fatura|documento)\s*[-]?\s*" + NUMBER_LABELS + r"?\s*[:.#]?\s*"
    r"([A-Z0-9][A-Z0-9/\-. ]{2,18}[0-9])", re.I)
DATE_LABEL = re.compile(
    r"(?:invoice\s*date|issue\s*date|fecha(?:\s*(?:de\s*)?(?:emisi[oó]n|factura))?|rechnungsdatum|date\s*(?:de\s*facture|d'[ée]mission)?|"
    r"data(?:\s*(?:fattura|documento|de\s*emiss[aã]o))?|datum)\s*[:.]?\s*"
    r"(\d{4}-\d{2}-\d{2}|\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{1,2}\s+de\s+[a-z]+\s+de\s+\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4}|[A-Za-z]+\s+\d{1,2},\s+\d{4})", re.I)
VAT = re.compile(r"\b(ES|DE|FR|IT|PT|IE)\s?([A-Z0-9]{8,12})\b")
TOTAL = re.compile(
    r"(?:total\s*factura|invoice\s*total|total\s*due|rechnungsbetrag|gesamtbetrag|summe\s*brutto|total\s*ttc|net\s*[àa]\s*payer|montant\s*ttc|"
    r"totale\s*(?:documento|fattura)?|total\s*a\s*pagar|total\s*\(eur\)|^total)\b[^\d\n-]*(" + NUM + ")", re.I | re.M)
CUSTOMER = re.compile(r"(?:client|customer|kunde|your|ihre|vs\.|cliente|bill\s*to|tva\s*client)", re.I)
FORMS = re.compile(r"\b(S\.L\.U?\.?|S\.A\.|S\.Coop\.|GmbH|AG|UG|SAS|SARL|SA|EURL|S\.r\.l\.s?\.?|S\.p\.A\.|S\.n\.c\.|Lda\.|Ltd|Limited|DAC)\b")


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def extract(text):
    out = {}
    lines = [clean(x) for x in text.splitlines() if clean(x)]
    # Supplier: first line that ends in a company legal form and is not in a customer block.
    for i, ln in enumerate(lines[:25]):
        if FORMS.search(ln) and not any(CUSTOMER.search(p) for p in lines[max(0, i - 2):i + 1]):
            out["supplier"] = ln
            break
    # Supplier VAT: first EU VAT ID whose line does not mention the customer.
    for ln in lines:
        m = VAT.search(ln.upper())
        if m and not CUSTOMER.search(ln):
            out["vat_id"] = m.group(1) + m.group(2)
            break
    m = INV_NUM.search(text)
    if m:
        out["invoice_number"] = clean(m.group(1))
    m = DATE_LABEL.search(text)
    if m:
        out["invoice_date"] = clean(m.group(1))
    totals = TOTAL.findall(text)
    if totals:
        out["total"] = totals[0].replace(" ", "").replace("\u202f", "")
    return out

