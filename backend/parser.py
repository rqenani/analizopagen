import re
from typing import List, Tuple, Dict, Any

def _safe_float(x: str) -> float:
    if x is None:
        return 0.0
    try:
        return float(x.replace(",", ""))
    except Exception:
        return 0.0

def parse_people_and_meta(text: str) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    if not text:
        return [], {"emri": "Subjekti i Panjohur", "muaji": "Muaji i Panjohur"}

    emri_match = re.search(r"Emri i Tatimpaguesit:\s*([\w\s]+?)\s*3\)", text)
    muaji_match = re.search(r"Muaji:\s*([A-Za-zÇËçë]+)", text)

    meta = {
        "emri": emri_match.group(1).strip() if emri_match else "Subjekti i Panjohur",
        "muaji": muaji_match.group(1).strip() if muaji_match else "Muaji i Panjohur",
    }

    cleaned = re.sub(r"(\r\n|\n|\r)", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned)

    # Match blocks like: <nr> <ID10> <free text until next person or Totali i Listepageses>
    person_regex = re.compile(r"(\d+)\s+(\w{10})\s+(.*?)(?=\s\d+\s+\w{10}|\s+Totali i Listepageses)", re.IGNORECASE | re.DOTALL)
    people: List[Dict[str, Any]] = []

    for m in person_regex.finditer(cleaned):
        ident = m.group(2).strip()
        block = m.group(3).strip()
        parts = block.split()

        name_parts = []
        numbers = []
        found_first_number = False
        for p in parts:
            if not found_first_number and re.match(r"^\d", p):
                found_first_number = True
            if found_first_number:
                numbers.append(p)
            else:
                name_parts.append(p)

        name = " ".join(name_parts).strip()

        # Expected at least 19 numeric tokens based on user's JS
        if len(numbers) >= 19:
            # Map indices as in the user's client code
            # indexes: 4 pagaBruto, 8 kontrShoqTotal, 11 kontrSuplTotal, 6 dhenesShoq, 7 marresShoq, 9 dhenesSupl, 10 marresSupl
            # 14 kontrShendetTotal, 15 pensionVullnetar, 18 tap
            def n(i): 
                try:
                    return _safe_float(numbers[i])
                except Exception:
                    return 0.0

            person = {
                "id": ident,
                "emri": name or f"Punonjësi {len(people)+1}",
                "pagaBruto": n(4),
                "kontrShoqTotal": n(8),
                "kontrSuplTotal": n(11),
                "kontrShoqDhenes": n(6),
                "kontrShoqMarres": n(7),
                "kontrSuplDhenes": n(9),
                "kontrSuplMarres": n(10),
                "kontrShendetTotal": n(14),
                "pensionVullnetar": n(15),
                "tap": n(18),
            }
            people.append(person)

    return people, meta

def _analyze_common(people: List[Dict[str, Any]]):
    rows = []
    totals = {
        "totalPagaBruto": 0.0,
        "totalKontrKompania": 0.0,
        "totalTAP": 0.0,
        "totalPagaNeto": 0.0,
        "totalDetyrime431": 0.0,
    }
    bankData = []
    fullData = []

    for p in people:
        kontrShendetNdarje = p["kontrShendetTotal"] / 2.0
        kontrKompaniaShoq = p["kontrShoqDhenes"] + p["kontrSuplDhenes"]
        kontrKompaniaShendet = kontrShendetNdarje
        kontrPunonjesiShoq = p["kontrShoqMarres"] + p["kontrSuplMarres"]
        kontrPunonjesiShendet = kontrShendetNdarje
        pagaNeto = p["pagaBruto"] - kontrPunonjesiShoq - kontrPunonjesiShendet - p["tap"] - p["pensionVullnetar"]

        totals["totalPagaBruto"] += p["pagaBruto"]
        totals["totalKontrKompania"] += (kontrKompaniaShoq + kontrKompaniaShendet)
        totals["totalTAP"] += p["tap"]
        totals["totalPagaNeto"] += pagaNeto
        totals["totalDetyrime431"] += (p["kontrShoqTotal"] + p["kontrSuplTotal"] + p["kontrShendetTotal"])

        bankData.append({"Emri / Mbiemri": p["emri"], "Paga Neto": round(pagaNeto, 2)})
        fullData.append({
            "ID": p["id"],
            "Emri": p["emri"],
            "Paga Bruto": round(p["pagaBruto"], 2),
            "Sig_Kompania": round(kontrKompaniaShoq + kontrKompaniaShendet, 2),
            "Sig_Punonjesi": round(kontrPunonjesiShoq + kontrPunonjesiShendet, 2),
            "TAP": round(p["tap"], 2),
            "Paga Neto": round(pagaNeto, 2),
        })

        rows.append({
            "id": p["id"],
            "emri": p["emri"],
            "pagaBruto": p["pagaBruto"],
            "sigPunonjes": kontrPunonjesiShoq + kontrPunonjesiShendet,
            "tap": p["tap"],
            "pagaNeto": pagaNeto,
        })

    return rows, totals, bankData, fullData

def analyze_pf(people: List[Dict[str, Any]], pf_index: int) -> Dict[str, Any]:
    person_fizik = dict(people[pf_index])
    others = [p for i, p in enumerate(people) if i != pf_index]

    # Heuristic from user's JS
    if person_fizik["pagaBruto"] == 0 and person_fizik["kontrShoqTotal"] == 9200:
        person_fizik["pagaBruto"] = 40000.0

    rows, totals, bankData, fullData = _analyze_common(others)

    kostoTotaleSigurimePF = person_fizik["kontrShoqTotal"] + person_fizik["kontrSuplTotal"] + person_fizik["kontrShendetTotal"]

    totalShpenzimPage = totals["totalPagaBruto"]
    totalShpenzimSigurime = totals["totalKontrKompania"] + kostoTotaleSigurimePF
    totalDetyrimePersonel = totals["totalPagaNeto"]
    totalDetyrimeSigurime = totals["totalDetyrime431"] + kostoTotaleSigurimePF
    totalDetyrimeTAP = totals["totalTAP"]

    totalDebit = totalShpenzimPage + totalShpenzimSigurime
    totalKredit = totalDetyrimePersonel + totalDetyrimeSigurime + totalDetyrimeTAP

    accounting = [
        {"llogaria": "Shpenzime Page (Punonjësit)", "kodi": "641", "debit": round(totalShpenzimPage,2), "kredit": ""},
        {"llogaria": "Shpenzime Sigurimesh (Biznesi)", "kodi": "644", "debit": round(totalShpenzimSigurime,2), "kredit": ""},
        {"llogaria": "Detyrime ndaj Personelit (Neto)", "kodi": "421", "debit": "", "kredit": round(totalDetyrimePersonel,2)},
        {"llogaria": "Detyrime për Sigurimet", "kodi": "431", "debit": "", "kredit": round(totalDetyrimeSigurime,2)},
        {"llogaria": "Detyrime për TAP", "kodi": "442", "debit": "", "kredit": round(totalDetyrimeTAP,2)},
    ]

    return {
        "type": "PF",
        "personFizik": {
            "id": person_fizik["id"],
            "emri": person_fizik["emri"],
            "pagaBrutoReferenc": round(person_fizik["pagaBruto"], 2),
            "kostoTotaleSigurime": round(kostoTotaleSigurimePF, 2),
        },
        "rows": rows,
        "accounting": accounting,
        "totals": {
            "totalDebit": round(totalDebit, 2),
            "totalKredit": round(totalKredit, 2),
        },
        "bankData": bankData,
        "fullData": fullData,
    }

def analyze_shpk(people: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows, totals, bankData, fullData = _analyze_common(people)

    totalDebit = totals["totalPagaBruto"] + totals["totalKontrKompania"]
    totalKredit = totals["totalPagaNeto"] + totals["totalDetyrime431"] + totals["totalTAP"]

    accounting = [
        {"llogaria": "Shpenzime Page", "kodi": "641", "debit": round(totals["totalPagaBruto"],2), "kredit": ""},
        {"llogaria": "Shpenzime Sigurimesh", "kodi": "644", "debit": round(totals["totalKontrKompania"],2), "kredit": ""},
        {"llogaria": "Detyrime ndaj Personelit (Neto)", "kodi": "421", "debit": "", "kredit": round(totals["totalPagaNeto"],2)},
        {"llogaria": "Detyrime për Sigurimet", "kodi": "431", "debit": "", "kredit": round(totals["totalDetyrime431"],2)},
        {"llogaria": "Detyrime për TAP", "kodi": "442", "debit": "", "kredit": round(totals["totalTAP"],2)},
    ]

    return {
        "type": "SHPK",
        "rows": rows,
        "accounting": accounting,
        "totals": {
            "totalDebit": round(totalDebit, 2),
            "totalKredit": round(totalKredit, 2),
        },
        "bankData": bankData,
        "fullData": fullData,
    }

def make_csv(export_type: str, analyzer_type: str, data: list):
    if not data:
        return "\ufeff", f"empty_{analyzer_type}.csv"

    # Determine header order
    headers = list(data[0].keys())
    # Build CSV with semicolons and European decimals
    lines = [";".join(headers)]
    for row in data:
        values = []
        for h in headers:
            v = row.get(h, "")
            if isinstance(v, (int, float)):
                values.append(f"{v:.2f}".replace(".", ","))
            else:
                # quote text, escape quotes
                s = str(v).replace('"', '""')
                values.append(f'"{s}"')
        lines.append(";".join(values))

    content = "\ufeff" + "\n".join(lines)
    filename = "pagat_neto_pf.csv" if (export_type == "bank" and analyzer_type == "PF") else \
               "analiza_e_plote_pf.csv" if (export_type != "bank" and analyzer_type == "PF") else \
               "pagat_neto_shpk.csv" if (export_type == "bank" and analyzer_type == "SHPK") else \
               "analiza_e_plote_shpk.csv"
    return content, filename