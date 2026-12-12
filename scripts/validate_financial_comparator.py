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
import pathlib, sys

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
DOC_CATEGORIE = {"offerta_o_delibera_bancaria", "term_sheet", "provvedimento_di_concessione", "preventivo_o_piano_spese",
                 "comunicazione_ente", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("strumenti", "aritmetica", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
STR_KEYS = {"id", "nome", "tipologia", "valori", "fonti_ids", "documenti_ids"} | vc.META
VAL_KEYS = {"id", "voce", "valore", "numero", "unita"} | vc.META
# Aritmetica sui soli valori dichiarati o letti: regole comuni in validator_common (check_aritmetica, lotto 3).
numbers_in, is_number, compute = vc.numbers_in, vc.is_number, vc.compute_arithmetic


def lenient(path):
    """Il valore come dichiarato o letto (importi, percentuali, durate come scritti) e i valori dei fatti."""
    return vc.is_value_path(path) or path.endswith("/valore") or path.endswith("/unita")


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
        vc.check_meta(s, lab, errs, vc.FACT_STATUSES, s.get("nome") is not None, identity=True)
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
            vc.check_number_as_written(v, vl, errs)
            if v.get("status") not in vc.KNOWN:
                open_items = True
            if isinstance(v.get("id"), str):
                valori[v["id"]] = v
                val_ids.append(v)
                targets.setdefault(v["id"], v.get("status"))
    vc.unique_ids(doc["strumenti"], "strumenti", errs)
    vc.unique_ids(val_ids, "valori", errs)

    vc.check_aritmetica(doc["aritmetica"], valori, errs)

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
