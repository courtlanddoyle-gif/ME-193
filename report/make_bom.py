"""Build the as-built Prototype 2 BOM (report Appendix C) in the report's own table format.

Usage: python make_bom.py <report.docx> <out.docx>
The report docx is only used as a formatting template (its BOM table rows are copied).
"""
import copy, sys
import docx

E = "*"  # estimated price marker
# (item, part no., vendor, qty, unit cost, estimated?)  -- qty is what is installed in Prototype 2
ELEC = [
    ("Control and motor drive", None),
    ("Microcontroller, Arduino Nano ESP32 with headers", "ABX00083", "DigiKey", 1, 19.30, 0),
    ("High-power motor driver, Pololu G2 18v17", "2991", "DigiKey", 1, 44.95, 0),
    ("12 V 60 RPM 775-size DC gearmotor with bracket", "775 12V 60RPM", "RobotShop", 1, 28.15, 0),
    ("3.3 V 600 mA step-down regulator, Pololu D36V6F3 (rail for future sensors)", "3791", "DigiKey", 1, 5.95, 0),
    ("Protoboard, Perma-Proto half-size (3-pack, 1 used)", "571", "DigiKey", 1, 12.50, 0),
    ("Power and protection", None),
    ("12 V 7 Ah sealed lead-acid battery, Power-Sonic", "PS-1270 F2", "DigiKey", 1, 35.37, 0),
    ("12 V 1 A smart battery charger, NOCO GENIUS1", "GENIUS1", "Amazon", 1, 34.95, 1),
    ("In-line ATO blade fuse holder, 16 AWG leads", "0FHA0001XP", "DigiKey", 1, 9.29, 0),
    ("ATO blade fuse, 15 A 32 V", "0287015.PXCN", "DigiKey", 1, 0.44, 0),
    ("P-channel MOSFET, \u221255 V (reverse-polarity protection)", "IRF4905PBF", "DigiKey", 1, 1.80, 0),
    ("Zener diode, 15 V 1 W (MOSFET gate protection)", "1N4744A", "DigiKey", 1, 0.20, 1),
    ("Resistor, 100 k\u03a9 1/4 W (MOSFET gate pull-down)", "\u2014", "DigiKey", 1, 0.10, 1),
    ("TVS diode, 17.1 V standoff, unidirectional", "P6KE20A", "DigiKey", 2, 0.70, 0),
    ("Electrolytic capacitor, 1000 \u00b5F 35 V (at motor driver)", "UVZ1V102MHD", "DigiKey", 1, 1.18, 0),
    ("Electrolytic capacitor, 470 \u00b5F 35 V (12 V bus)", "UVR1V471MPD", "DigiKey", 1, 0.61, 0),
    ("Ceramic capacitor, 0.1 \u00b5F 50 V (3.3 V rail)", "C320C104K5R5TA", "DigiKey", 1, 1.49, 0),
    ("Insulated female quick-disconnect, 0.250 in (battery terminals)", "DPF14-250FIB-C", "DigiKey", 2, 0.50, 1),
    ("Enclosures and wiring", None),
    ("Clear-lid polycarbonate enclosure, IP67, 8.6 \u00d7 6.3 in (motor box and battery box)", "PTR-28483-C", "DigiKey", 2, 16.50, 0),
    ("Cable gland, PG9, 4\u20136.4 mm", "NG-9512", "DigiKey", 2, 1.90, 0),
    ("IP68 breathable protective vent, M12", "VENT-PS1NBK-N8002", "DigiKey", 2, 4.43, 0),
    ("Lever wire connector, 5-port (12 V and GND buses)", "221-415", "DigiKey", 2, 1.20, 1),
    ("Lever wire connector, 3-port (battery box)", "221-413", "DigiKey", 2, 0.90, 1),
    ("Hook-up wire, 16 AWG stranded, red, 25 ft", "\u2014", "DigiKey", 1, 8.00, 1),
    ("Hook-up wire, 16 AWG stranded, black, 25 ft", "\u2014", "DigiKey", 1, 8.00, 1),
    ("Hook-up wire spool set, 22 AWG solid, 6 \u00d7 25 ft", "1311", "Adafruit", 1, 15.95, 0),
    ("Heat-shrink tubing assortment", "\u2014", "DigiKey", 1, 10.00, 1),
]
MECH = [
    ("Wall panel and door (drawings ME-74-005 to -011)", None),
    ("Lumber, 2 \u00d7 4 in \u00d7 8 ft SPF stud (wall frame, feet, booster block)", "321711458", "Home Depot", 2, 5.00, 0),
    ("Sanded plywood project panel, 1/2 in \u00d7 2 ft \u00d7 4 ft (wall panel, door, top strip, extension)", "202093791", "Home Depot", 1, 27.26, 0),
    ("Exterior wood screws, assorted (wood frame)", "\u2014", "Home Depot", 1, 10.00, 1),
    ("Drawer slides, stainless (vertical door guides), pair", "13875A12", "McMaster-Carr", 1, 40.62, 0),
    ("Winch drive (drawings ME-74-004, -014 to -019)", None),
    ("Acetal (Delrin) rod, 2 in dia. (winch drum sections)", "\u2014", "McMaster-Carr", 1, 30.00, 1),
    ("304 stainless steel sheet (drum plates, drum bracket, pin brackets, adapter plate)", "8983K117", "McMaster-Carr", 1, 11.69, 0),
    ("304 stainless steel rod, 3/4 in (motor shaft coupler)", "89325K17", "McMaster-Carr", 1, 14.87, 0),
    ("304 stainless steel shaft, 3/8 in \u00d7 6 in (intermediate shaft)", "89535K87", "McMaster-Carr", 1, 2.33, 1),
    ("Lip seal, 3/8 in shaft (enclosure shaft exit)", "9562K42", "McMaster-Carr", 2, 10.00, 1),
    ("Micro cheek block, 22 mm (cable pulleys)", "233", "Harken", 2, 24.00, 1),
    ("Cable and manual release", None),
    ("Stainless steel wire rope, FEP coated (per ft)", "3423T31", "McMaster-Carr", 10, 1.65, 0),
    ("Wire rope clamp", "31985T19", "McMaster-Carr", 6, 1.85, 0),
    ("Clevis pin, 18-8 stainless (manual-release pin), pack", "92390A269", "McMaster-Carr", 1, 8.00, 1),
    ("Cotter pin, pack of 25 (retains clevis pin)", "92375A200", "McMaster-Carr", 1, 14.18, 0),
    ("Fasteners (all stainless)", None),
    ("Screw, 2 in long, 18-8 (winch drum stack, 4 used), pack", "92314A253", "McMaster-Carr", 1, 8.00, 1),
    ("Nylon-insert locknut, 18-8 (winch drum stack, 4 used), pack", "91831A011", "McMaster-Carr", 1, 6.00, 1),
    ("Screw, 18-8 (top pulley, 2 used), pack", "92210A151", "McMaster-Carr", 1, 8.00, 1),
    ("Nylon-insert locknut, 18-8 (top pulley, 2 used), pack", "91831A007", "McMaster-Carr", 1, 6.00, 1),
    ("Wood screw, stainless (pin brackets and bottom pulley, 5 used), pack", "90294A150", "McMaster-Carr", 1, 8.00, 1),
    ("Hex bolt, M5 \u00d7 16, with flat washer and hex nut, 18-8 (motor bracket)", "\u2014", "Hardware store", 4, 1.00, 1),
    ("Pan-head wood screw, #8 \u00d7 5/16 in, stainless (adapter plate to enclosure)", "\u2014", "Hardware store", 9, 0.25, 1),
    ("Set screw, M3 \u00d7 8, stainless (shaft coupler)", "\u2014", "Hardware store", 2, 0.50, 1),
    ("Sealing", None),
    ("Silicone sealant (enclosures, shaft and cable entries, bolts)", "\u2014", "Home Depot", 1, 6.50, 1),
]
UNUSED = [
    ("Purchased for planned features (not installed in Prototype 2)", None),
    ("Precision real-time clock breakout, DS3231 (planned)", "3013", "Adafruit", 1, 17.50, 0),
    ("Lithium coin cell, CR1220 (clock backup, planned)", "380", "Adafruit", 1, 0.95, 0),
    ("Current, voltage and power sensor, INA260 breakout (planned stall detection)", "4226", "Adafruit", 1, 9.95, 0),
    ("Limit switch (planned door end-stops)", "D2HW-C201H", "DigiKey", 1, 2.00, 1),
    ("Piezo buzzer, PS1240", "160", "Adafruit", 1, 1.50, 0),
    ("Red and green 5 mm LEDs with 330 \u03a9 resistors", "WP7113SRD / SGD", "DigiKey", 1, 1.09, 0),
    ("12 V push-pull solenoid (locking pin, dropped from design)", "413", "Adafruit", 1, 14.95, 0),
]

money = lambda v: f"${v:,.2f}"


def set_text(cell, text, bold=None):
    p = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    runs = p.runs
    if not runs:
        r = p.add_run(text)
    else:
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
        r = runs[0]
    if bold is not None:
        r.bold = bold


def build_table(tmpl, rows, start, total_label):
    tbl = copy.deepcopy(tmpl._tbl)
    t = docx.table.Table(tbl, tmpl._parent)
    trs = t._tbl.xpath("./w:tr")
    hdr, cat, item, tot = trs[0], trs[1], trs[2], trs[-1]
    for tr in trs[1:]:
        tbl.remove(tr)
    n, total = start, 0.0
    for row in rows:
        if row[1] is None:
            tr = copy.deepcopy(cat); tbl.append(tr)
            set_text(docx.table._Row(tr, t).cells[0], row[0])
            continue
        name, pn, ven, q, u, est = row
        tr = copy.deepcopy(item); tbl.append(tr)
        c = docx.table._Row(tr, t).cells
        line = q * u
        total += line
        for i, v in enumerate((str(n), name, pn, ven, str(q), money(u) + (E if est else ""), money(line))):
            set_text(c[i], v)
        n += 1
    tr = copy.deepcopy(tot); tbl.append(tr)
    c = docx.table._Row(tr, t).cells
    set_text(c[1], total_label); set_text(c[6], money(total))
    return tbl, n, total


def para(doc, text, bold=False, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = bold; r.italic = italic
    return p


def main(src, out):
    doc = docx.Document(src)
    tmpl = doc.tables[9]
    body = doc.element.body
    for el in list(body):
        if not el.tag.endswith("sectPr"):
            body.remove(el)
    sect = body[-1]
    para(doc, "C. Bill of Materials", bold=True)
    para(doc, "This BOM lists the parts installed in Prototype 2. Quantities are the amounts used; items sold "
              "only in packs or lengths are listed as one pack. Custom parts are made from the stock items "
              "below, as shown in the drawings in Appendix H (ME-74-001 to ME-74-021). Prices marked * are "
              "estimates. Parts bought for planned features but not installed are listed separately and are "
              "not included in the prototype total.")
    t1, n, s1 = build_table(tmpl, ELEC, 1, "Total, electronics")
    body.insert(len(body) - 1, t1); para(doc, "")
    t2, n, s2 = build_table(tmpl, MECH, n, "Total, mechanical")
    body.insert(len(body) - 1, t2)
    para(doc, "")
    para(doc, f"Prototype 2 total (as built): {money(s1 + s2)}", bold=True)
    para(doc, "")
    t3, n, s3 = build_table(tmpl, UNUSED, n, "Total, not installed")
    body.insert(len(body) - 1, t3)
    para(doc, "")
    para(doc, "* Estimated price.", italic=True)
    # keep section properties last
    body.remove(sect); body.append(sect)
    doc.save(out)
    print(f"electronics {money(s1)}  mechanical {money(s2)}  total {money(s1+s2)}  not installed {money(s3)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
