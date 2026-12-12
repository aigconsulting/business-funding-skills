#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-application-planner (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_application_planner.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto), il piano della domanda: elementi da preparare (sezioni, allegati, dichiarazioni, firme, registrazioni
o accessi) e termini, SOLO come letti in un testo incollato ed esaminato o dichiarati dall'utente, i responsabili solo
dichiarati, i collegamenti fra elementi e termini, documenti, fonti da consultare per categoria, domande, rinvii e
rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di date calcolate o ricavate a ritroso, di
giudizi sui tempi («siete in tempo»), di conclusioni sull'ammissibilità e di invii. NON verifica che il piano sia
completo e NON verifica che le fonti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-application-planner"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto")
ESSENZIALI = ("misura", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI = {"sezione_domanda", "allegato", "dichiarazione", "firma", "registrazione_o_accesso", "altro"}
DOC_CATEGORIE = {"comunicazione_ente", "documento_interno", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("elementi", "termini", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
EL_KEYS = {"id", "tipo", "descrizione", "testo_letto", "riferimento_fonte", "responsabile", "termine_ids", "fonti_ids",
           "documenti_ids"} | vc.META
TERM_KEYS = {"id", "descrizione", "value", "riferimento_fonte", "fonti_ids", "documenti_ids"} | vc.META
RESP_STATUSES = {"DICHIARATO", "MANCANTE", "DA_CONFERMARE", "NON_APPLICABILE"}
EXTRA_KEY_PARTS = ("ritroso", "margine", "tempo_resid", "giorni_rest", "countdown", "in_tempo", "cronoprogramma_calcolat")


def check_read_point(it, lab, errs):
    """Voce letta: parole del testo e punto solo se esaminata; VERIFICATO li richiede."""
    if it.get("examined") is not True:
        if it.get("riferimento_fonte") is not None or it.get("testo_letto") is not None:
            errs.append(f"{lab}: testo_letto e riferimento_fonte solo per una voce letta in un testo incollato ed esaminato "
                        "(una voce dichiarata li ha null)")
    if it.get("status") == "VERIFICATO":
        for k in ("riferimento_fonte",) + (("testo_letto",) if "testo_letto" in it else ()):
            if vc.is_placeholder(it.get(k)):
                errs.append(f"{lab}: VERIFICATO richiede {k} (dove e come si legge nel testo esaminato)")


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, extra_key_parts=EXTRA_KEY_PARTS)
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
    termini = {t["id"]: t for t in doc["termini"] if isinstance(t, dict) and isinstance(t.get("id"), str)}
    avviso_read = any(f.get("categoria") == PRIMARY and f.get("examined") is True for f in by_id.values())

    open_items = False
    targets = dict(st)
    for i, t in enumerate(doc["termini"], 1):
        lab = f"termine {i}"
        if not vc.keys_exact(t, TERM_KEYS, lab, errs):
            continue
        if vc.is_placeholder(t.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (che cosa scade o si apre, senza date calcolate)")
        vc.opt_text(t.get("value"), f"{lab}: value", errs)
        vc.check_meta(t, lab, errs, vc.FACT_STATUSES, t.get("value") is not None)
        vc.check_fonti_ids(t.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(t.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(t, by_id, docs, lab, errs)
        check_read_point(t, lab, errs)
        if t.get("status") not in vc.KNOWN:
            open_items = True
    vc.unique_ids(doc["termini"], "termini", errs)

    for i, e in enumerate(doc["elementi"], 1):
        lab = f"elemento {i}"
        if not vc.keys_exact(e, EL_KEYS, lab, errs):
            continue
        if e.get("tipo") not in TIPI:
            errs.append(f"{lab}: tipo '{e.get('tipo')}' non ammesso (ammessi: {', '.join(sorted(TIPI))})")
        if vc.is_placeholder(e.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (sintesi neutra dell'elemento da preparare)")
        vc.opt_text(e.get("testo_letto"), f"{lab}: testo_letto", errs)
        vc.opt_text(e.get("riferimento_fonte"), f"{lab}: riferimento_fonte", errs)
        vc.check_meta(e, lab, errs, vc.ITEM_STATUSES, True, value_needs_value=False)
        vc.check_fonti_ids(e.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(e.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(e, by_id, docs, lab, errs)
        check_read_point(e, lab, errs)
        vc.check_ids(e.get("termine_ids"), termini, lab, errs, "termine_ids")
        r = e.get("responsabile")
        if vc.check_fact(r, f"{lab}, responsabile", errs, RESP_STATUSES):
            if e.get("status") == "NON_APPLICABILE" and r.get("status") != "NON_APPLICABILE":
                errs.append(f"{lab}: elemento NON_APPLICABILE: anche il responsabile è NON_APPLICABILE")
            if r.get("status") not in vc.KNOWN + ("NON_APPLICABILE",):
                open_items = True
            if isinstance(e.get("id"), str):
                targets[f"{e['id']}.responsabile"] = r.get("status")
        if e.get("status") not in vc.KNOWN + ("NON_APPLICABILE",):
            open_items = True
    vc.unique_ids(doc["elementi"], "elementi", errs)

    for coll in ("elementi", "termini", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    if not blocked_fonti and not avviso_read:
        blocked_fonti = "testo dell'avviso non incollato né esaminato: sezioni, allegati, firme e termini non si possono leggere"
        if not blocked_data:
            avvisi = {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}
            if not any(isinstance(q, dict) and q.get("resolves") in avvisi for q in doc["questions"]):
                errs.append("questions: senza avviso incollato serve una domanda che ne chieda il testo (resolves: id della "
                            "fonte avviso_o_bando)")
    if avviso_read and not doc["elementi"]:
        errs.append("elementi: l'avviso è incollato ed esaminato: il piano riporta almeno un elemento letto")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if open_items:
        blockers.append("elementi, responsabili o termini non dichiarati né letti, da confermare o in conflitto")
    if not doc["termini"]:
        blockers.append("nessun termine letto o dichiarato")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("elementi", "termini"), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_application_planner.py", validate))
