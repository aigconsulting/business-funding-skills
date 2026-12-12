#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-execution-reporting (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_execution_reporting.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(operazione, soggetto), le regole sulle spese e sulla rendicontazione SOLO lette nei testi incollati ed esaminati
(avviso, atto, disciplinare), il registro di avanzamento e quello delle spese con valori dichiarati o letti (il numero di
un importo compare nell'importo scritto; in una voce letta, l'importo e il valore compaiono nel testo letto), la fase
della spesa come dichiarata o letta («riconosciuta dall'ente» solo se letta in una comunicazione dell'ente), le
operazioni aritmetiche SOLO su valori dichiarati o letti, ricalcolate, documenti, fonti da consultare per categoria,
domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di spese dichiarate
ammissibili o rendicontabili dalla skill, di previsioni del saldo o dei tempi di pagamento e di invii. NON valuta le spese
e NON verifica che le fonti o i documenti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-execution-reporting"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("operazione", "soggetto")
ESSENZIALI = ("operazione", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TEMI = {"spese", "giustificativi", "pagamenti", "periodo", "rendicontazione", "variazioni", "altro"}
FASI = {"preventivata", "ordinata", "fatturata", "pagata", "rendicontata_dall_impresa", "riconosciuta_dall_ente"}
UNITA = {"euro", "altro"}
RULE_STATUSES = {"VERIFICATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}  # solo lette, mai dichiarate
DOC_CATEGORIE = {"fattura_o_giustificativo", "quietanza_o_pagamento", "relazione_o_sal", "comunicazione_ente", "altro"}
FONTI = {"avviso_o_bando", "atto_o_contratto", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("regole", "avanzamento", "spese", "aritmetica", "documenti", "fonti_da_consultare", "questions", "rinvii",
         "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
RULE_KEYS = {"id", "tema", "descrizione", "testo_letto", "riferimento_fonte", "fonti_ids", "documenti_ids"} | vc.META
AV_KEYS = {"id", "attivita", "valore", "testo_letto", "riferimento_fonte", "fonti_ids", "documenti_ids"} | vc.META
SP_KEYS = {"id", "descrizione", "fase", "importo", "numero", "unita", "testo_letto", "riferimento_fonte", "fonti_ids",
           "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("rendicontabil", "riconoscibil", "saldo_previst", "saldo_atteso", "spettant", "rischio", "revoca",
                   "esito_spesa")
EXTRA_MERIT = vc.SPEND_DECIDED + vc.TIME_FORECAST + vc.ACTION_CLAIM + vc.PROMISE


def lenient(path):
    """Valori dei fatti, valore dell'avanzamento, importo e unità della spesa come dichiarati o letti."""
    return vc.is_value_path(path) or path.endswith(("/valore", "/importo", "/unita"))


def common_item(it, lab, errs, by_id, docs, allowed, has_value, value_needs_value):
    vc.opt_text(it.get("testo_letto"), f"{lab}: testo_letto", errs)
    vc.opt_text(it.get("riferimento_fonte"), f"{lab}: riferimento_fonte", errs)
    vc.check_meta(it, lab, errs, allowed, has_value, value_needs_value=value_needs_value)
    vc.check_fonti_ids(it.get("fonti_ids"), by_id, lab, errs, required=False)
    vc.check_documenti_ids(it.get("documenti_ids"), docs, lab, errs)
    vc.check_examined_basis(it, by_id, docs, lab, errs)
    vc.check_read_point(it, lab, errs)


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, extra_key_parts=EXTRA_KEY_PARTS, extra_merit=EXTRA_MERIT, lenient=lenient)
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
    any_read = any(f.get("examined") is True for f in by_id.values())
    avviso_read = any(f.get("categoria") == PRIMARY and f.get("examined") is True for f in by_id.values())

    open_items, targets = False, dict(st)
    for i, r in enumerate(doc["regole"], 1):
        lab = f"regola {i}"
        if not vc.keys_exact(r, RULE_KEYS, lab, errs):
            continue
        if r.get("tema") not in TEMI:
            errs.append(f"{lab}: tema '{r.get('tema')}' non ammesso (ammessi: {', '.join(sorted(TEMI))})")
        if vc.is_placeholder(r.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (sintesi neutra della regola letta)")
        common_item(r, lab, errs, by_id, docs, RULE_STATUSES, True, False)
        if r.get("status") != "CONFLITTO_FONTI" and r.get("examined") is not True:
            errs.append(f"{lab}: una regola sulle spese o sulla rendicontazione si legge solo in un testo incollato ed esaminato "
                        "(mai dichiarata né scritta a memoria)")
        if r.get("status") != "VERIFICATO":
            open_items = True
        if isinstance(r.get("id"), str):
            targets.setdefault(r["id"], r.get("status"))
    vc.unique_ids(doc["regole"], "regole", errs)

    for i, a in enumerate(doc["avanzamento"], 1):
        lab = f"avanzamento {i}"
        if not vc.keys_exact(a, AV_KEYS, lab, errs):
            continue
        if vc.is_placeholder(a.get("attivita")):
            errs.append(f"{lab}: attivita reale richiesta (attività o milestone, sintesi neutra)")
        vc.opt_text(a.get("valore"), f"{lab}: valore", errs)
        common_item(a, lab, errs, by_id, docs, vc.FACT_STATUSES, a.get("valore") is not None, True)
        vc.check_as_written(a, "valore", lab, errs)
        if a.get("status") not in vc.KNOWN:
            open_items = True
        if isinstance(a.get("id"), str):
            targets.setdefault(a["id"], a.get("status"))
    vc.unique_ids(doc["avanzamento"], "avanzamento", errs)

    spese = {}
    for i, s in enumerate(doc["spese"], 1):
        lab = f"spesa {i}"
        if not vc.keys_exact(s, SP_KEYS, lab, errs):
            continue
        if vc.is_placeholder(s.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa è la spesa, senza giudizi)")
        if s.get("fase") not in FASI:
            errs.append(f"{lab}: fase '{s.get('fase')}' non ammessa (ammesse: {', '.join(sorted(FASI))})")
        # Tema 9 della prima prova cieca: il dato essenziale della spesa è l'importo; senza importo la voce è MANCANTE
        # (anche se l'utente dichiara la spesa o il pagamento) e `unita` è null.
        if s.get("importo") is None:
            if s.get("unita") is not None:
                errs.append(f"{lab}: importo null: unita null (l'unità è quella dell'importo scritto o dichiarato)")
        elif s.get("unita") not in UNITA:
            errs.append(f"{lab}: unita '{s.get('unita')}' non ammessa (ammesse: {', '.join(sorted(UNITA))})")
        if s.get("importo") is None and s.get("status") in vc.KNOWN:
            errs.append(f"{lab}: spesa o pagamento dichiarati senza importo: MANCANTE con importo, numero e unita null e nota "
                        "che cita le parole dell'utente (il dato essenziale della spesa è l'importo)")
        vc.opt_text(s.get("importo"), f"{lab}: importo", errs)
        common_item(s, lab, errs, by_id, docs, vc.FACT_STATUSES, s.get("importo") is not None, True)
        vc.check_number_as_written(s, lab, errs, text_field="importo")
        vc.check_as_written(s, "importo", lab, errs)
        if s.get("fase") == "riconosciuta_dall_ente":
            ente = [x for x in s.get("documenti_ids") or [] if isinstance(x, str) and docs.get(x, {}).get("categoria") ==
                    "comunicazione_ente" and docs[x].get("fornito") is True]
            if s.get("status") != "VERIFICATO" or not ente:
                errs.append(f"{lab}: fase riconosciuta_dall_ente solo se letta in una comunicazione dell'ente fornita ed "
                            "esaminata (VERIFICATO): la skill non riconosce spese")
        if s.get("status") not in vc.KNOWN:
            open_items = True
        if isinstance(s.get("id"), str):
            spese[s["id"]] = s
            targets.setdefault(s["id"], s.get("status"))
    vc.unique_ids(doc["spese"], "spese", errs)
    vc.check_aritmetica(doc["aritmetica"], spese, errs, homogeneous="fase")

    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc, sections=("spese", "avanzamento"))
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    if avviso_read and not doc["regole"]:
        errs.append("regole: l'avviso è incollato ed esaminato: la scheda riporta almeno una regola letta sulle spese o sulla "
                    "rendicontazione")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if not any_read:
        blockers.append("nessun testo incollato da cui leggere le regole sulle spese")
    if open_items:
        blockers.append("regole, avanzamento o spese da confermare, mancanti o in conflitto")
    if not (doc["spese"] or doc["avanzamento"]):
        blockers.append("registro di avanzamento e spese vuoto")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("regole", "avanzamento", "spese"), categories=FONTI)
    if blocked and doc["aritmetica"]:
        errs.append("aritmetica: nessuna operazione in una scheda bloccata")
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_execution_reporting.py", validate))
