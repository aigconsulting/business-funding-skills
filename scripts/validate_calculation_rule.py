#!/usr/bin/env python3
"""Valida la scheda di business-funding-calculation-rule: forma, citazioni che contengono il valore, formule ammesse.

Uso: python3 scripts/validate_calculation_rule.py scheda.json
Non esegue il calcolo, non legge le fonti e non attesta che la regola sia interpretata bene.
"""
import json
import re
import sys
from pathlib import Path

KEYS = {"scheda_version", "misura", "outcome", "outcome_reason", "caso", "beneficio", "regola", "valori", "limiti",
        "passaggi", "questions"}
OUTCOMES = ("COMPLETO", "BLOCCATO_DA_FONTI", "BLOCCATO_DA_DATI")
FUNCTIONS = {"SUM", "MIN", "MAX", "ABS", "IF", "AND", "OR", "NOT", "PMT", "IPMT", "PPMT"}
CONSTANTS = {"0", "1", "12"}
NAME = re.compile(r"[a-z][a-z0-9_]{0,30}")
WORDS = {
    1: r"un[oa]?|annual[ei]|unic[oa]", 2: r"due|semestral[ei]|biennal[ei]", 3: r"tre|quadrimestral[ei]|triennal[ei]",
    4: r"quattro|trimestral[ei]|quadriennal[ei]", 5: r"cinque|quinquennal[ei]", 6: r"sei|bimestral[ei]",
    7: r"sette|settennal[ei]", 8: r"otto", 9: r"nove", 10: r"dieci|decennal[ei]", 12: r"dodici|mensil[ei]",
    15: r"quindici", 20: r"venti",
}
UNITS = {"mila": 1000, "milione": 10**6, "milioni": 10**6, "mln": 10**6}


def italian(text):
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", text):
        text = text.replace(".", "")
    try:
        return float(text.replace(",", "."))
    except ValueError:
        return None


def states(quote, value, unit):
    """La citazione contiene il valore, in cifre o a parole."""
    if unit == "%":
        found = re.findall(r"(\d+(?:[.,]\d+)*)\s*(?:%|per\s*cento)", quote, re.I)
        return any(italian(n) == value for n in found)
    for number, scale in re.findall(r"(\d+(?:[.,]\d+)*)\s*(mila|milion[ei]|mln)?", quote, re.I):
        amount = italian(number)
        if amount is not None and value in (amount, round(amount * UNITS.get(scale.lower(), 1), 6)):
            return True
    return any(n == value and re.search(rf"\b(?:{words})\b", quote, re.I) for n, words in WORDS.items())


def check_formula(formula, known):
    if not isinstance(formula, str) or not formula.strip() or len(formula) > 300:
        return "formula mancante o troppo lunga"
    if re.search(r"[^A-Za-z0-9_+\-*/^(),<>=.\s]", formula):
        return "simbolo non ammesso"
    if formula.count("(") != formula.count(")"):
        return "parentesi non chiuse"
    for m in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?", formula):
        token = m.group()
        if token[0].isdigit():
            if token not in CONSTANTS:
                return f"numero senza fonte: {token}"
        elif token in FUNCTIONS and formula[m.end():].lstrip().startswith("("):
            continue
        elif token not in known:
            return f"nome sconosciuto: {token}"
    return None


def validate(d):
    if not isinstance(d, dict):
        return ["la scheda deve essere un oggetto JSON"]
    errors = [f"chiave mancante: {k}" for k in sorted(KEYS - d.keys())]
    errors += [f"chiave non prevista: {k}" for k in sorted(d.keys() - KEYS)]
    if errors:
        return errors
    if d["scheda_version"] != "1.0":
        errors.append("scheda_version: atteso 1.0")
    for k in ("misura", "outcome_reason", "caso", "beneficio", "regola"):
        if not isinstance(d[k], str):
            errors.append(f"{k}: atteso testo")
    for k in ("valori", "limiti", "passaggi", "questions"):
        if not isinstance(d[k], list):
            errors.append(f"{k}: atteso elenco")
        elif k != "questions" and not all(isinstance(x, dict) for x in d[k]):
            errors.append(f"{k}: attesi oggetti")
    if errors:
        return errors
    if not d["misura"].strip():
        errors.append("misura: mancante")
    if len(d["questions"]) > 3 or not all(isinstance(q, str) and q.strip() for q in d["questions"]):
        errors.append("questions: al massimo 3 domande non vuote")
    if d["outcome"] not in OUTCOMES:
        return errors + ["outcome: non previsto"]
    if d["outcome"] != "COMPLETO":
        if len(d["outcome_reason"].strip()) < 15:
            errors.append("outcome_reason: manca il motivo")
        if d["valori"] or d["limiti"] or d["passaggi"]:
            errors.append("scheda bloccata: valori, limiti e passaggi devono essere vuoti")
        if d["outcome"] == "BLOCCATO_DA_DATI" and not d["questions"]:
            errors.append("BLOCCATO_DA_DATI: manca la domanda sul dato")
        return errors
    if d["outcome_reason"] or d["questions"]:
        errors.append("COMPLETO: outcome_reason e questions devono essere vuoti")
    for k in ("caso", "beneficio", "regola"):
        if not d[k].strip():
            errors.append(f"{k}: mancante")
    known, sourced = set(), set()

    def name(x, where):
        n = x.get("nome")
        if not isinstance(n, str) or not NAME.fullmatch(n) or n in known:
            errors.append(f"{where}: nome non valido o ripetuto")
            return None
        if not isinstance(x.get("etichetta"), str) or not x["etichetta"].strip():
            errors.append(f"{where}: etichetta mancante")
        return n

    for i, v in enumerate(d["valori"], 1):
        where = f"valori[{i}]"
        n = name(v, where)
        value, unit = v.get("valore"), v.get("unita")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            errors.append(f"{where}: valore non numerico")
            continue
        if not isinstance(unit, str) or not unit.strip():
            errors.append(f"{where}: unita mancante")
        quote = v.get("citazione")
        if v.get("origine") == "fonte":
            if not re.fullmatch(r"S[1-9]\d*", str(v.get("fonte"))):
                errors.append(f"{where}: fonte mancante")
            if not isinstance(quote, str) or not 12 <= len(quote) <= 250:
                errors.append(f"{where}: citazione da 12 a 250 caratteri")
            elif not states(quote, value, unit):
                errors.append(f"{where}: la citazione non contiene il valore")
            sourced.add(n)
        elif v.get("origine") in ("impresa", "ipotesi"):
            if v.get("fonte") or quote:
                errors.append(f"{where}: fonte e citazione solo con origine fonte")
            if v["origine"] == "ipotesi" and unit != "€":
                errors.append(f"{where}: un'ipotesi è solo un importo in euro")
        else:
            errors.append(f"{where}: origine non prevista")
        known.add(n)
    if not d["passaggi"]:
        errors.append("passaggi: nessun passaggio di calcolo")
    depends = {n: {n} for n in known}
    last = None
    for i, s in enumerate(d["passaggi"], 1):
        where = f"passaggi[{i}]"
        n = name(s, where)
        problem = check_formula(s.get("formula"), known)
        if problem:
            errors.append(f"{where}: {problem}")
        used = set(re.findall(r"[a-z][a-z0-9_]*", str(s.get("formula")))) & known
        depends[n] = set().union({n}, *(depends[u] for u in used))
        known.add(n)
        last = n
    if d["passaggi"] and not depends[last] & sourced:
        errors.append("il risultato non usa nessun valore della fonte")
    for i, c in enumerate(d["limiti"], 1):
        if not isinstance(c.get("etichetta"), str) or not c["etichetta"].strip():
            errors.append(f"limiti[{i}]: etichetta mancante")
        problem = check_formula(c.get("formula"), known)
        if problem or not re.search(r"[<>=]", str(c.get("formula"))):
            errors.append(f"limiti[{i}]: {problem or 'atteso un confronto'}")
    return errors


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    errors = validate(data)
    for e in errors:
        print("FAIL: " + e, file=sys.stderr)
    if not errors:
        print("PASS: scheda valida (forma, non interpretazione della regola)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
