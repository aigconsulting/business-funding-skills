#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-funding-financial-comparator (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_financial_comparator.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(strumenti, fabbisogno, soggetto), gli strumenti con la tipologia e i valori SOLO dichiarati dall'utente o letti in un
testo incollato (il numero di un valore deve comparire nel valore scritto), le operazioni aritmetiche SOLO su valori
dichiarati o letti e ricalcolate dal validatore, fonti da consultare per categoria, documenti, domande, rinvii e
rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di giudizi di convenienza, raccomandazioni,
stime, previsioni, tassi o importi inventati. NON valuta gli strumenti e NON verifica che le fonti dicano quanto
riportato.
"""
import math, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-funding-financial-comparator"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("soggetto", "fabbisogno")
ESSENZIALI = ("strumenti", "fabbisogno", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
VOCI = {"importo_richiesto", "importo_concesso_o_offerto", "importo_massimo_indicato", "spesa_ammissibile_indicata",
        "intensita_o_percentuale", "tasso_di_interesse", "durata", "preammortamento", "garanzia_richiesta",
        "quota_di_capitale_offerta", "valutazione_indicata", "costi_e_commissioni", "quota_a_carico_dell_impresa",
        "tempi_di_erogazione", "altro"}
UNITA = {"euro", "percentuale", "mesi", "anni", "giorni", "altro"}
OPERAZIONI = {"somma", "differenza", "prodotto", "rapporto"}
DOC_CATEGORIE = {"offerta_o_delibera_bancaria", "term_sheet", "provvedimento_di_concessione", "preventivo_o_piano_spese",
                 "comunicazione_ente", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("strumenti", "aritmetica", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
STR_KEYS = {"id", "nome", "tipologia", "valori", "fonti_ids", "documenti_ids"} | vc.META
VAL_KEYS = {"id", "voce", "valore", "numero", "unita"} | vc.META
ARI_KEYS = {"id", "operazione", "operandi", "risultato", "descrizione"}
NUM_RE = re.compile(r"\d[\d.\s]*(?:,\d+)?|\d+(?:\.\d+)?")


def lenient(path):
    """Il valore come dichiarato o letto (importi, percentuali, durate come scritti) e i valori dei fatti."""
    return vc.is_value_path(path) or path.endswith("/valore") or path.endswith("/unita")


def numbers_in(text):
    """Numeri scritti nel testo, letti sia con il punto delle migliaia (250.000) sia con il punto decimale (0.5)."""
    out = set()
    for tok in NUM_RE.findall(text or ""):
        tok = tok.strip().replace(" ", "")
        for cand in (tok.replace(".", "").replace(",", "."), tok.replace(",", ".")):
            try:
                out.add(float(cand))
            except ValueError:
                pass
    return out


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def compute(op, vals, units):
    if op == "somma":
        return sum(vals)
    if op == "differenza":
        return vals[0] - vals[1]
    if op == "rapporto":
        return None if vals[1] == 0 else vals[0] / vals[1]
    r = 1.0
    for v, u in zip(vals, units):
        r *= v / 100 if u == "percentuale" else v
    return r


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, lenient=lenient)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    allowed_rinvii = (vc.repo_skills(ROOT) if skills is None else set(skills)) - {SELF}
    for k in FATTI:
        if not vc.check_fact(doc[k], k, errs):
            return errs
    st = {k: doc[k].get("status") for k in FATTI}
    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], FONTI, errs)
    vc.check_documenti(doc["documenti"], DOC_CATEGORIE, errs)
    docs = vc.doc_index(doc["documenti"])

    targets = dict(st)
    if doc["strumenti"] == []:
        targets["strumenti"] = "MANCANTE"  # nessuno strumento dichiarato o letto: dato essenziale aperto
    open_items, valori, val_ids = False, {}, []
    for i, s in enumerate(doc["strumenti"], 1):
        lab = f"strumento {i}"
        if not vc.keys_exact(s, STR_KEYS, lab, errs):
            continue
        vc.opt_text(s.get("nome"), f"{lab}: nome", errs)
        vc.check_meta(s, lab, errs, vc.FACT_STATUSES, s.get("nome") is not None)
        vc.check_fonti_ids(s.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(s.get("documenti_ids"), docs, lab, errs)
        if not (s.get("fonti_ids") or s.get("documenti_ids")):
            errs.append(f"{lab}: indicare almeno una fonte da consultare o un documento (fonti_ids o documenti_ids)")
        vc.check_examined_basis(s, by_id, docs, lab, errs)
        sid = s.get("id")
        if isinstance(sid, str):
            targets.setdefault(sid, s.get("status"))
        if vc.check_fact(s["tipologia"], f"{lab}, tipologia", errs, enum=vc.TIPOLOGIE):
            vc.check_examined_basis(dict(s["tipologia"], fonti_ids=s.get("fonti_ids"), documenti_ids=s.get("documenti_ids")),
                                    by_id, docs, f"{lab}, tipologia", errs)
            if isinstance(sid, str):
                targets[f"{sid}.tipologia"] = s["tipologia"].get("status")
            if s["tipologia"].get("status") not in vc.KNOWN:
                open_items = True
        if s.get("status") not in vc.KNOWN:
            open_items = True
        if not isinstance(s.get("valori"), list):
            errs.append(f"{lab}: valori deve essere un elenco")
            continue
        if not s["valori"]:
            open_items = True
        for j, v in enumerate(s["valori"], 1):
            vl = f"{lab}, valore {j}"
            if not vc.keys_exact(v, VAL_KEYS, vl, errs):
                continue
            if v.get("voce") not in VOCI:
                errs.append(f"{vl}: voce '{v.get('voce')}' non ammessa (ammesse: {', '.join(sorted(VOCI))})")
            if v.get("unita") not in UNITA:
                errs.append(f"{vl}: unita '{v.get('unita')}' non ammessa (ammesse: {', '.join(sorted(UNITA))})")
            vc.opt_text(v.get("valore"), f"{vl}: valore", errs)
            vc.check_meta(v, vl, errs, vc.FACT_STATUSES, v.get("valore") is not None)
            vc.check_examined_basis(dict(v, fonti_ids=s.get("fonti_ids"), documenti_ids=s.get("documenti_ids")), by_id, docs, vl, errs)
            n = v.get("numero")
            if n is not None:
                if not is_number(n):
                    errs.append(f"{vl}: numero deve essere un numero oppure null")
                elif v.get("valore") is None:
                    errs.append(f"{vl}: numero senza valore: il numero si ricava solo dal valore dichiarato o letto")
                elif not any(math.isclose(n, x, rel_tol=1e-9, abs_tol=1e-9) for x in numbers_in(v["valore"])):
                    errs.append(f"{vl}: il numero {n} non compare nel valore scritto: si riporta il numero dichiarato o letto, "
                                "mai un numero ricavato o stimato")
            if v.get("status") not in vc.KNOWN:
                open_items = True
            if isinstance(v.get("id"), str):
                valori[v["id"]] = v
                val_ids.append(v)
                targets.setdefault(v["id"], v.get("status"))
    vc.unique_ids(doc["strumenti"], "strumenti", errs)
    vc.unique_ids(val_ids, "valori", errs)

    for i, a in enumerate(doc["aritmetica"], 1):
        lab = f"aritmetica {i}"
        if not vc.keys_exact(a, ARI_KEYS, lab, errs):
            continue
        op, ops = a.get("operazione"), a.get("operandi")
        if op not in OPERAZIONI:
            errs.append(f"{lab}: operazione '{op}' non ammessa (ammesse: {', '.join(sorted(OPERAZIONI))})")
            continue
        if vc.is_placeholder(a.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa mostra l'operazione, senza giudizi)")
        if not isinstance(ops, list) or len(ops) < 2 or any(not isinstance(x, str) for x in ops):
            errs.append(f"{lab}: operandi: almeno due id di valori")
            continue
        if op in ("differenza", "rapporto") and len(ops) != 2:
            errs.append(f"{lab}: {op} richiede esattamente due operandi")
            continue
        vs = [valori.get(x) for x in ops]
        if any(v is None for v in vs):
            errs.append(f"{lab}: operandi devono essere id di valori della scheda (nessuna costante, tasso o importo aggiunto)")
            continue
        if any(v.get("status") not in vc.KNOWN or not is_number(v.get("numero")) for v in vs):
            errs.append(f"{lab}: l'aritmetica usa solo valori DICHIARATO o VERIFICATO con il loro numero")
            continue
        units = [v.get("unita") for v in vs]
        if op in ("somma", "differenza") and len(set(units)) != 1:
            errs.append(f"{lab}: {op} solo fra valori con la stessa unità")
            continue
        if op == "prodotto" and units.count("percentuale") > 1:
            errs.append(f"{lab}: prodotto con al massimo una percentuale")
            continue
        res = compute(op, [float(v["numero"]) for v in vs], units)
        r = a.get("risultato")
        if res is None:
            errs.append(f"{lab}: rapporto con divisore zero")
        elif not is_number(r) or not math.isclose(r, res, rel_tol=1e-6, abs_tol=0.01):
            errs.append(f"{lab}: risultato {r} diverso dall'aritmetica sugli operandi ({round(res, 6)})")
    vc.unique_ids(doc["aritmetica"], "aritmetica", errs)

    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    ess = {"strumenti": targets.get("strumenti", "DICHIARATO"), "fabbisogno": st["fabbisogno"], "soggetto": st["soggetto"]}
    blocked_data, blocked_fonti = vc.blocked_by(ess, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if open_items:
        blockers.append("strumenti con tipologia o valori non dichiarati né letti, da confermare o in conflitto")
    if len(doc["strumenti"]) < 2:
        blockers.append("meno di due strumenti da confrontare")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("strumenti",), categories=FONTI)
    if blocked:
        for i, s in enumerate(doc["strumenti"], 1):
            for j, v in enumerate(s.get("valori") or [] if isinstance(s, dict) else [], 1):
                if isinstance(v, dict) and v.get("status") in ("MANCANTE", "PROPOSTA"):
                    errs.append(f"strumento {i}, valore {j}: voce {v.get('status')} in una scheda bloccata: si registrano solo i "
                                "valori dichiarati o letti (la skill non apre voci)")
        if doc["aritmetica"]:
            errs.append("aritmetica: nessuna operazione in una scheda bloccata")
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_financial_comparator.py", validate))
