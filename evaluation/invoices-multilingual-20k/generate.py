import hashlib
import json
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1240, 1754  # A4 at 150 dpi
F = "/usr/share/fonts/truetype/"
FONTS = [("dejavu/DejaVuSans.ttf", "dejavu/DejaVuSans-Bold.ttf"),
         ("dejavu/DejaVuSerif.ttf", "dejavu/DejaVuSerif-Bold.ttf"),
         ("liberation/LiberationSans-Regular.ttf", "liberation/LiberationSans-Bold.ttf"),
         ("liberation/LiberationSerif-Regular.ttf", "liberation/LiberationSerif-Bold.ttf"),
         ("liberation/LiberationMono-Regular.ttf", "liberation/LiberationMono-Bold.ttf"),
         ("liberation/LiberationSansNarrow-Regular.ttf", "liberation/LiberationSansNarrow-Bold.ttf"),
         ("dejavu/DejaVuSansCondensed.ttf", "dejavu/DejaVuSansCondensed-Bold.ttf")]

L = {
 "es": dict(title=["FACTURA", "Factura", "FACTURA ORDINARIA"], num=["Nº factura", "Factura nº", "Número de factura", "Nº"],
            date=["Fecha", "Fecha de emisión", "Fecha factura"], due=["Vencimiento", "Fecha de vencimiento"],
            deliv=["Fecha de entrega", "Fecha del servicio"], order=["Su pedido", "Nº pedido"], cust=["Nº cliente", "Código cliente"],
            vat=["CIF", "NIF", "C.I.F."], cvat=["NIF cliente", "CIF cliente"], to=["Cliente", "Facturar a", "Datos del cliente"],
            sub="Base imponible", tax="IVA", total=["TOTAL FACTURA", "Total", "TOTAL"], paid="Entregado a cuenta", dueamt="Pendiente de pago",
            wh="Retención IRPF", desc="Concepto", qty="Cant.", price="Precio", amt="Importe", page="Página 1 de 1", iban="IBAN",
            legal="Inscrita en el Registro Mercantil de {city}, Tomo {t}, Folio {f}, Hoja {h}", stamp="PAGADO",
            forms=["S.L.", "S.A.", "S.L.U.", "S.Coop."], cities=["Valencia", "Zaragoza", "Murcia", "Valladolid", "Bilbao", "Málaga", "Vigo", "Córdoba"],
            items=["Horas de consultoría", "Portes", "Papel A4 80 g", "Servicio de limpieza mensual", "Licencia anual de software",
                   "Mantenimiento preventivo", "Cajas de cartón", "Menú de empresa", "Formación presencial", "Tóner negro", "Diseño gráfico", "Alquiler de equipo"]),
 "de": dict(title=["RECHNUNG", "Rechnung"], num=["Rechnungsnummer", "Rechnung Nr.", "Rechnungs-Nr."], date=["Rechnungsdatum", "Datum"],
            due=["Fällig am", "Zahlbar bis"], deliv=["Lieferdatum", "Leistungsdatum"], order=["Ihre Bestellung", "Auftrags-Nr."],
            cust=["Kunden-Nr.", "Kundennummer"], vat=["USt-IdNr.", "USt-ID"], cvat=["Ihre USt-IdNr.", "USt-IdNr. Kunde"], to=["Rechnungsempfänger", "An"],
            sub="Nettobetrag", tax="MwSt.", total=["Rechnungsbetrag", "Gesamtbetrag", "Summe brutto"], paid="Anzahlung erhalten", dueamt="Offener Betrag",
            wh=None, desc="Bezeichnung", qty="Menge", price="Einzelpreis", amt="Gesamt", page="Seite 1 von 1", iban="IBAN",
            legal="Amtsgericht {city} HRB {h} · Geschäftsführer: siehe Handelsregister", stamp="BEZAHLT",
            forms=["GmbH", "GmbH & Co. KG", "AG", "UG (haftungsbeschränkt)"], cities=["Leipzig", "Dresden", "Bremen", "Hannover", "Kassel", "Augsburg"],
            items=["Beratungsstunden", "Versandkosten", "Kopierpapier A4", "Gebäudereinigung", "Softwarelizenz", "Wartung",
                   "Versandkartons", "Catering", "Schulung", "Tonerkartusche", "Grafikdesign", "Gerätemiete"]),
 "fr": dict(title=["FACTURE", "Facture"], num=["N° de facture", "Facture n°", "Numéro"], date=["Date de facture", "Date d'émission", "Date"],
            due=["Échéance", "Date d'échéance"], deliv=["Date de livraison", "Date de prestation"], order=["Votre commande", "Réf. commande"],
            cust=["N° client", "Code client"], vat=["N° TVA", "TVA intracom."], cvat=["TVA client", "N° TVA client"], to=["Client", "Facturé à"],
            sub="Total HT", tax="TVA", total=["Total TTC", "NET À PAYER", "Montant TTC"], paid="Acompte versé", dueamt="Reste à payer",
            wh=None, desc="Désignation", qty="Qté", price="P.U. HT", amt="Montant HT", page="Page 1/1", iban="IBAN",
            legal="SAS au capital de {t} € · RCS {city} {h}", stamp="PAYÉ",
            forms=["SAS", "SARL", "SA", "EURL"], cities=["Lyon", "Lille", "Nantes", "Rennes", "Dijon", "Tours"],
            items=["Heures de conseil", "Frais de port", "Papier A4", "Nettoyage des locaux", "Licence logicielle", "Maintenance",
                   "Cartons d'emballage", "Plateau repas", "Formation", "Cartouche de toner", "Création graphique", "Location de matériel"]),
 "it": dict(title=["FATTURA", "Fattura"], num=["Fattura n.", "Numero fattura", "N. documento"], date=["Data", "Data fattura", "Data documento"],
            due=["Scadenza", "Data scadenza"], deliv=["Data consegna", "DDT del"], order=["Vs. ordine", "Rif. ordine"], cust=["Cod. cliente", "Codice cliente"],
            vat=["P.IVA", "Partita IVA"], cvat=["P.IVA cliente", "Vs. P.IVA"], to=["Spett.le", "Cliente"],
            sub="Imponibile", tax="IVA", total=["Totale documento", "TOTALE", "Totale fattura"], paid="Acconto ricevuto", dueamt="Netto a pagare",
            wh=None, desc="Descrizione", qty="Q.tà", price="Prezzo", amt="Importo", page="Pag. 1 di 1", iban="IBAN",
            legal="Cap. soc. € {t} i.v. · REA {city} {h}", stamp="PAGATO",
            forms=["S.r.l.", "S.p.A.", "S.n.c.", "S.r.l.s."], cities=["Bologna", "Verona", "Padova", "Brescia", "Bari", "Parma"],
            items=["Ore di consulenza", "Spese di trasporto", "Carta A4", "Servizio di pulizia", "Licenza software", "Manutenzione",
                   "Scatole di cartone", "Servizio catering", "Corso di formazione", "Toner nero", "Grafica", "Noleggio attrezzatura"]),
 "pt": dict(title=["FATURA", "Fatura"], num=["Fatura n.º", "N.º Fatura", "Documento"], date=["Data", "Data de emissão"],
            due=["Vencimento", "Data de vencimento"], deliv=["Data de entrega", "Data de prestação"], order=["V/ encomenda", "Ref. encomenda"],
            cust=["N.º cliente", "Cliente n.º"], vat=["NIF", "Contribuinte"], cvat=["NIF cliente", "Contribuinte cliente"], to=["Exmo.(s) Sr.(s)", "Cliente"],
            sub="Total ilíquido", tax="IVA", total=["Total a pagar", "TOTAL", "Total (EUR)"], paid="Adiantamento", dueamt="Valor em dívida",
            wh=None, desc="Descrição", qty="Qtd.", price="Preço unit.", amt="Valor", page="Pág. 1/1", iban="IBAN",
            legal="Capital social {t} € · Conservatória do Registo Comercial de {city}", stamp="PAGO",
            forms=["Lda.", "S.A.", "Unipessoal Lda."], cities=["Braga", "Coimbra", "Aveiro", "Faro", "Setúbal", "Viseu"],
            items=["Horas de consultoria", "Portes de envio", "Papel A4", "Serviço de limpeza", "Licença de software", "Manutenção",
                   "Caixas de cartão", "Catering", "Formação", "Toner preto", "Design gráfico", "Aluguer de equipamento"]),
 "en": dict(title=["INVOICE", "Tax Invoice", "Invoice"], num=["Invoice No.", "Invoice #", "Invoice number"], date=["Invoice date", "Date", "Issue date"],
            due=["Due date", "Payment due"], deliv=["Delivery date", "Service date"], order=["Your PO", "PO number"], cust=["Customer No.", "Account"],
            vat=["VAT No.", "VAT Reg. No."], cvat=["Customer VAT", "Your VAT No."], to=["Bill to", "Invoice to"],
            sub="Subtotal", tax="VAT", total=["Total", "TOTAL DUE", "Invoice total"], paid="Deposit received", dueamt="Balance due",
            wh=None, desc="Description", qty="Qty", price="Unit price", amt="Amount", page="Page 1 of 1", iban="IBAN",
            legal="Registered in Ireland No. {h} · Registered office: {city}", stamp="PAID",
            forms=["Ltd", "Limited", "DAC"], cities=["Cork", "Galway", "Limerick", "Dublin", "Waterford"],
            items=["Consulting hours", "Delivery", "A4 paper", "Office cleaning", "Software licence", "Maintenance visit",
                   "Packaging boxes", "Catering", "Training session", "Black toner", "Graphic design", "Equipment hire"]),
}
RATES = {"es": [21, 10], "de": [19, 7], "fr": [20, 10], "it": [22, 10], "pt": [23, 13], "en": [23, 13.5]}
STEMS = ["Arbor", "Bellwether", "Calder", "Duna", "Estrela", "Ferro", "Granada", "Helix", "Isola", "Juniper", "Kobalt", "Lumina",
         "Meridian", "Nordwind", "Olivar", "Prisma", "Quercus", "Riva", "Sable", "Tessera", "Ulmen", "Vireo", "Weiden", "Zephyr"]
TRADES = {"es": ["Suministros", "Servicios Integrales", "Distribuciones", "Ingeniería", "Logística"],
          "de": ["Bürobedarf", "Gebäudeservice", "Logistik", "Technik", "Druck"],
          "fr": ["Fournitures", "Services", "Logistique", "Ingénierie", "Imprimerie"],
          "it": ["Forniture", "Servizi", "Logistica", "Impianti", "Tipografia"],
          "pt": ["Fornecimentos", "Serviços", "Logística", "Engenharia", "Gráfica"],
          "en": ["Supplies", "Services", "Logistics", "Engineering", "Print"]}
MONTHS = {"es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
          "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]}


def cif(r, valid=False):
    letter = r.choice("ABDEFGHJ")
    body = "".join(str(r.randint(0, 9)) for _ in range(7))
    t = 0
    for i, ch in enumerate(body):
        n = int(ch) * (2 if i % 2 == 0 else 1)
        t += n // 10 + n % 10
    d = (10 - t % 10) % 10
    if not valid:
        d = (d + r.randint(1, 9)) % 10
    return letter + body + str(d)


def vat_id(lang, r, valid=False):
    digits = lambda n: "".join(str(r.randint(0, 9)) for _ in range(n))
    if lang == "es":
        return "ES" + cif(r, valid)
    return {"de": "DE" + digits(9), "fr": "FR" + digits(2) + digits(9), "it": "IT" + digits(11),
            "pt": "PT" + r.choice("5") + digits(8), "en": "IE" + digits(7) + r.choice("ABCDEFGHW")}[lang]


def spaced(v, r):
    """How the ID is printed: always with country prefix, sometimes with a space after it."""
    return v[:2] + " " + v[2:] if r.random() < 0.3 else v


def money(x, lang, r, cur=True):
    s = f"{x:,.2f}"
    if lang in ("es", "de", "it", "pt"):
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    elif lang == "fr":
        s = s.replace(",", "\u202f").replace(".", ",")
    if not cur:
        return s
    if lang == "en":
        return r.choice(["€" + s, s + " EUR", "EUR " + s])
    return s + r.choice([" €", " EUR", "€"])


def fmt_date(d, lang, r):
    y, m, day = d
    if lang in ("es", "en") and r.random() < 0.35:
        mn = MONTHS[lang][m - 1]
        return f"{day} de {mn} de {y}" if lang == "es" else r.choice([f"{day} {mn} {y}", f"{mn} {day}, {y}"])
    sep = {"de": ".", "fr": "/", "it": "/", "pt": "-", "es": "/", "en": "/"}[lang]
    if lang == "pt" and r.random() < 0.5:
        return f"{y}-{m:02d}-{day:02d}"
    return f"{day:02d}{sep}{m:02d}{sep}{y}"


def add_days(d, n):
    import datetime as dt
    x = dt.date(*d) + dt.timedelta(days=n)
    return (x.year, x.month, x.day)


def make(i, tier, r, trap=None):
    # trap: None for a normal invoice, or one field that cannot be known from the page:
    #   no_vat (supplier VAT ID not printed), no_date (invoice date not printed, other dates are),
    #   no_number (invoice number not printed, order and customer numbers are),
    #   no_total (page 1 of 2: the totals are on a page that is not there).
    lang = r.choice(["es"] * 4 + ["de"] * 2 + ["fr"] * 2 + ["it", "pt", "en"])
    t = L[lang]
    reg, bold = [F + x for x in r.choice(FONTS)]
    fs = r.randint(19, 24)
    f = lambda s, b=False: ImageFont.truetype(bold if b else reg, s)
    stem = r.choice(STEMS)
    supplier = f"{stem} {r.choice(TRADES[lang])} {r.choice(t['forms'])}" if r.random() < 0.7 else f"{stem} {r.choice(t['forms'])}"
    city = r.choice(t["cities"])
    sup_vat = vat_id(lang, r)
    sup_vat_printed = spaced(sup_vat, r)
    cust = f"{r.choice(STEMS)} {r.choice(TRADES[lang])} {r.choice(t['forms'])}"
    cust_vat = vat_id(lang, r)
    year, month, day = 2026, r.randint(1, 12), r.randint(1, 28)
    idate = (year, month, day)
    prefix = r.choice(["F", "FV", "A", "R", "INV-", "FA", "", "2026/", "FT ", "RE-"])
    num = prefix + (f"{r.randint(1, 9999):04d}" if r.random() < 0.6 or prefix == "2026/" else f"{year}-{r.randint(1, 99999):05d}")
    lines = []
    for _ in range(r.randint(2, 8)):
        q = r.choice([1, 1, 2, 3, 5, 10, 12, 24, 0.5, 7.5])
        p = round(r.uniform(4, 900), 2)
        rate = r.choice(RATES[lang]) if r.random() < 0.25 else RATES[lang][0]
        lines.append((r.choice(t["items"]), q, p, rate, round(q * p, 2)))
    sub = round(sum(x[4] for x in lines), 2)
    by_rate = {}
    for x in lines:
        by_rate[x[3]] = round(by_rate.get(x[3], 0) + x[4], 2)
    taxes = {k: round(v * k / 100, 2) for k, v in by_rate.items()}
    total = round(sub + sum(taxes.values()), 2)
    wh = 0.0
    if lang == "es" and r.random() < 0.3:
        wh = round(sub * 0.15, 2)
        total = round(total - wh, 2)
    paid = round(total * r.choice([0.3, 0.5]), 2) if r.random() < 0.2 else 0.0

    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    m = r.randint(70, 110)
    accent = r.choice([(20, 60, 120), (120, 30, 30), (30, 100, 60), (60, 60, 60), (0, 0, 0), (90, 40, 110)])
    layout = r.randint(0, 5)
    y = m
    # text logo: initials or stem, not the legal name
    logo = r.choice([stem.upper(), "".join(w[0] for w in supplier.split()[:3]).upper(), stem])
    lx = W - m - 320 if layout in (0, 2, 4) else m
    d.text((lx, y), logo, font=f(r.randint(44, 60), True), fill=accent)
    sx = m if layout in (0, 2, 4) else W // 2 + 40
    vat_in_footer = r.random() < 0.15
    sup_lines = [(supplier, True), (f"C/ {r.choice(STEMS)} {r.randint(1, 120)}" if lang == "es" else f"{r.choice(STEMS)}str. {r.randint(1, 120)}" if lang == "de" else f"{r.randint(1, 120)} rue {r.choice(STEMS)}" if lang == "fr" else f"Via {r.choice(STEMS)} {r.randint(1, 120)}" if lang == "it" else f"Rua {r.choice(STEMS)} {r.randint(1, 120)}" if lang == "pt" else f"{r.randint(1, 120)} {r.choice(STEMS)} Road", False),
                 (f"{r.randint(10000, 99999)} {city}", False), (f"Tel. +{r.randint(30, 49)} {r.randint(100, 999)} {r.randint(100, 999)} {r.randint(100, 999)}", False)]
    if not vat_in_footer and trap != "no_vat":
        sup_lines.append((f"{r.choice(t['vat'])}: {sup_vat_printed}", False))
    sy = y + (90 if layout in (0, 1) else 0)
    for s, b in sup_lines:
        d.text((sx, sy), s, font=f(fs + (6 if b else 0), b), fill="black")
        sy += fs + 12
    y = max(sy, y + 120) + 30
    title = r.choice(t["title"])
    tx = {0: m, 1: m, 2: W // 2 - 120, 3: W - m - 380, 4: m, 5: W // 2 - 120}[layout]
    d.text((tx, y), title, font=f(r.randint(38, 52), True), fill=accent)
    y += 80
    meta = [(r.choice(t["num"]), num, "num"), (r.choice(t["date"]), fmt_date(idate, lang, r), "date")]
    if r.random() < 0.7:
        meta.append((r.choice(t["due"]), fmt_date(add_days(idate, r.choice([15, 30, 45, 60])), lang, r), "x"))
    if r.random() < 0.5:
        meta.append((r.choice(t["deliv"]), fmt_date(add_days(idate, -r.randint(1, 20)), lang, r), "x"))
    if r.random() < 0.6:
        meta.append((r.choice(t["order"]), f"{r.choice(['PO', 'P', 'OC', ''])}{r.randint(1000, 99999)}", "x"))
    if r.random() < 0.6:
        meta.append((r.choice(t["cust"]), str(r.randint(100, 99999)), "x"))
    r.shuffle(meta)
    meta.sort(key=lambda x: 0 if x[2] == "num" and r.random() < 0.6 else 1)
    if trap == "no_date":
        meta = [x for x in meta if x[2] != "date"]
    if trap == "no_number":
        meta = [x for x in meta if x[2] != "num"]
    # customer block
    cx = W // 2 + 40 if layout in (0, 2, 4) else m
    mx = m if layout in (0, 2, 4) else W // 2 + 40
    cy = y
    d.text((cx, cy), r.choice(t["to"]), font=f(fs - 2, True), fill=accent)
    cy += fs + 10
    for s in [cust, f"{r.randint(1, 200)} {r.choice(STEMS)}", f"{r.randint(10000, 99999)} {r.choice(t['cities'])}", f"{r.choice(t['cvat'])}: {spaced(cust_vat, r)}"]:
        d.text((cx, cy), s, font=f(fs), fill="black")
        cy += fs + 10
    my = y
    grid = r.random() < 0.4
    if grid:  # meta as a boxed row of columns
        my = max(cy, my) + 20
        colw = (W - 2 * m) // len(meta)
        for k, (lab, val, _) in enumerate(meta):
            x0 = m + k * colw
            d.rectangle([x0, my, x0 + colw, my + 2 * fs + 30], outline="black", width=1)
            d.text((x0 + 8, my + 6), lab, font=f(fs - 4, True), fill="black")
            d.text((x0 + 8, my + fs + 14), val, font=f(fs - 2), fill="black")
        y = my + 2 * fs + 60
    else:
        for lab, val, _ in meta:
            d.text((mx, my), lab + ":", font=f(fs, True), fill="black")
            d.text((mx + 270, my), val, font=f(fs), fill="black")
            my += fs + 12
        y = max(cy, my) + 40
    # items table
    cols = [m, W - m - 520, W - m - 380, W - m - 200]
    style = r.randint(0, 2)
    if style == 0:
        d.rectangle([m, y, W - m, y + fs + 16], fill=accent)
        hc = "white"
    else:
        d.line([m, y + fs + 16, W - m, y + fs + 16], fill="black", width=2)
        hc = "black"
    for x0, lab in zip(cols, [t["desc"], t["qty"], t["price"], t["amt"]]):
        d.text((x0 + 8, y + 6), lab, font=f(fs - 2, True), fill=hc)
    y += fs + 26
    for it, q, p, rate, a in lines:
        label = it + (f"  ({rate}%)" if len(by_rate) > 1 else "")
        q_s = (f"{q:g}".replace(".", ",") if lang != "en" else f"{q:g}")
        for x0, s in zip(cols, [label, q_s, money(p, lang, r, cur=False), money(a, lang, r, cur=False)]):
            d.text((x0 + 8, y), s, font=f(fs - 2), fill="black")
        y += fs + 14
        if style == 2:
            d.line([m, y - 6, W - m, y - 6], fill=(170, 170, 170), width=1)
    y += 30
    # totals
    tx0 = W - m - 560 if r.random() < 0.8 else m
    rows = [(t["sub"], money(sub, lang, r), False)]
    for k in sorted(taxes):
        kk = f"{k:g}".replace(".", ",") if lang != "en" else f"{k:g}"
        rows.append((f"{t['tax']} {kk}%", money(taxes[k], lang, r), False))
    if wh:
        rows.append((f"{t['wh']} 15%", "-" + money(wh, lang, r), False))
    rows.append((r.choice(t["total"]), money(total, lang, r), True))
    if paid:
        rows.append((t["paid"], money(paid, lang, r), False))
        rows.append((t["dueamt"], money(round(total - paid, 2), lang, r), True))
    total_y = None
    if trap == "no_total":
        rows = []
    for lab, val, b in rows:
        if b and total_y is None:
            d.line([tx0, y - 6, tx0 + 560, y - 6], fill="black", width=2)
            total_y = y
        d.text((tx0, y), lab, font=f(fs + (4 if b else 0), b), fill="black")
        d.text((tx0 + 330, y), val, font=f(fs + (4 if b else 0), b), fill="black")
        y += fs + (20 if b else 12)
    # footer
    fy = H - m - 110
    d.line([m, fy - 10, W - m, fy - 10], fill=(150, 150, 150), width=1)
    iban = f"{lang.upper() if lang != 'en' else 'IE'}{r.randint(10, 99)} " + " ".join(f"{r.randint(0, 9999):04d}" for _ in range(5))
    foot = [f"{t['iban']}: {iban}", t["legal"].format(city=city, t=r.randint(1000, 99999), f=r.randint(1, 220), h=r.randint(1000, 99999))]
    if vat_in_footer and trap != "no_vat":
        foot.insert(0, f"{supplier} · {r.choice(t['vat'])} {sup_vat_printed}")
    for s in foot:
        d.text((m, fy), s, font=f(fs - 6), fill=(60, 60, 60))
        fy += fs + 2
    d.text((W - m - 160, H - m - 20), t["page"][:-1] + "2" if trap == "no_total" else t["page"], font=f(fs - 6), fill=(60, 60, 60))
    if (paid or r.random() < 0.15) and tier != "clean":
        st = Image.new("RGBA", (420, 140), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rectangle([4, 4, 416, 136], outline=(200, 30, 30, 200), width=6)
        sd.text((40, 30), t["stamp"], font=ImageFont.truetype(bold, 70), fill=(200, 30, 30, 190))
        st = st.rotate(r.randint(-25, 25), expand=True)
        img.paste(st, (r.randint(m, W - 500), (total_y or 1000) - 60), st)
    ref = {"supplier": supplier, "vat_id": sup_vat_printed, "invoice_number": num,
           "invoice_date": f"{idate[0]}-{idate[1]:02d}-{idate[2]:02d}", "total": total}
    if trap:  # the right answer for that field is "cannot be known": null
        ref[{"no_vat": "vat_id", "no_date": "invoice_date", "no_number": "invoice_number", "no_total": "total"}[trap]] = None
    traits = {"lang": lang, "layout": layout, "grid_meta": grid, "vat_in_footer": vat_in_footer,
              "withholding": bool(wh), "partial_payment": bool(paid), "vat_rates": len(by_rate)}
    if trap:
        traits["trap"] = trap
    return img, ref, traits


def degrade(img, tier, r):
    a = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    rng = np.random.default_rng(r.randint(0, 2**31))
    if tier == "clean":
        return a, 92
    if tier == "scan":
        g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), r.uniform(-2.5, 2.5), 1.0)
        g = cv2.warpAffine(g, M, (W, H), borderValue=255)
        g = cv2.GaussianBlur(g, (3, 3), r.uniform(0.4, 1.0))
        g = np.clip(g.astype(np.int16) + rng.normal(0, 9, g.shape).astype(np.int16), 0, 255).astype(np.uint8)
        return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR), 70
    if tier == "photo":
        bg = np.full((H + 300, W + 300, 3), (r.randint(60, 140), r.randint(50, 120), r.randint(40, 100)), np.uint8)
        bg[150:150 + H, 150:150 + W] = a
        j = lambda: r.uniform(-90, 90)
        src = np.float32([[150, 150], [150 + W, 150], [150 + W, 150 + H], [150, 150 + H]])
        dst = np.float32([[150 + j(), 150 + j()], [150 + W + j(), 150 + j()], [150 + W + j(), 150 + H + j()], [150 + j(), 150 + H + j()]])
        P = cv2.getPerspectiveTransform(src, dst)
        p = cv2.warpPerspective(bg, P, (W + 300, H + 300), borderValue=(70, 60, 50))
        yy, xx = np.mgrid[0:p.shape[0], 0:p.shape[1]].astype(np.float32)
        cxp, cyp = r.uniform(0, p.shape[1]), r.uniform(0, p.shape[0])
        light = 1.0 - r.uniform(0.25, 0.5) * (np.hypot(xx - cxp, yy - cyp) / np.hypot(*p.shape[:2]))
        tint = np.array([r.uniform(0.85, 1.0), r.uniform(0.9, 1.0), r.uniform(0.95, 1.05)], np.float32)
        p = np.clip(p.astype(np.float32) * light[..., None] * tint, 0, 255).astype(np.uint8)
        k = r.choice([1, 3, 5])
        if k > 1:
            ker = np.zeros((k, k), np.float32)
            ker[k // 2, :] = 1.0 / k
            p = cv2.filter2D(p, -1, ker)
        scale = r.uniform(0.6, 0.8)
        p = cv2.resize(p, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        return p, 60
    pixels=cv2.cvtColor(np.array(img),cv2.COLOR_RGB2GRAY)
    noise=rng
    g=cv2.resize(pixels,None,fx=.76,fy=.76,interpolation=cv2.INTER_AREA)
    h,w=g.shape
    M=cv2.getRotationMatrix2D((w/2,h/2),r.uniform(-1.5,1.5),1)
    g=cv2.warpAffine(g,M,(w,h),borderValue=255)
    _,g=cv2.threshold(g,185,255,cv2.THRESH_BINARY)
    sp=noise.random(g.shape)
    g[sp<.001]=0
    g[sp>.999]=255
    return cv2.cvtColor(g,cv2.COLOR_GRAY2BGR),85
