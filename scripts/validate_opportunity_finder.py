#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-funding-opportunity-finder (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_opportunity_finder.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misure, finalità, soggetto) e il territorio, il registro delle misure (ente, misura, stato dell'avviso, scadenza letta)
SOLO come dichiarate dall'utente o lette in un testo incollato, le fonti da consultare per categoria, documenti, domande,
rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di raccomandazioni, scadenze
calcolate, importi e conclusioni sull'ammissibilità. NON cerca misure, NON verifica che una misura esista o sia aperta e
NON verifica che le fonti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-funding-opportunity-finder"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("soggetto", "finalita", "territorio")
ESSENZIALI = ("misure", "finalita", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
STATI_AVVISO = {"aperto", "chiuso", "di_prossima_apertura", "sospeso", "risorse_esaurite"}
DOC_CATEGORIE = {"comunicazione_ente", "segnalazione_di_terzi", "documento_interno", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche", "pagina_ufficiale_misura"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("misure", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
SUB = ("ente", "stato_avviso", "scadenza_letta")
MISURA_KEYS = {"id", "misura", "fonti_ids", "documenti_ids"} | set(SUB) | vc.META


def lenient(path):
    """Valori dichiarati o letti: scadenza come scritta nel testo (anche con termini), valori dei fatti."""
    return vc.is_value_path(path)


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

    targets = {k: st[k] for k in FATTI}
    if doc["misure"] == []:
        targets["misure"] = "MANCANTE"  # nessuna misura dichiarata o letta: dato essenziale aperto
    items_open = False
    for i, m in enumerate(doc["misure"], 1):
        lab = f"misura {i}"
        if not vc.keys_exact(m, MISURA_KEYS, lab, errs):
            continue
        vc.opt_text(m.get("misura"), f"{lab}: misura", errs)
        vc.check_meta(m, lab, errs, vc.FACT_STATUSES, m.get("misura") is not None, identity=True)
        vc.check_fonti_ids(m.get("fonti_ids"), by_id, lab, errs)
        vc.check_documenti_ids(m.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(m, by_id, docs, lab, errs)
        if m.get("status") not in vc.KNOWN:
            items_open = True
        mid = m.get("id")
        if isinstance(mid, str):
            targets.setdefault(mid, m.get("status"))
        for k in SUB:
            sl = f"{lab}, {k}"
            if not vc.check_fact(m[k], sl, errs, enum=STATI_AVVISO if k == "stato_avviso" else None):
                continue
            sub = dict(m[k], fonti_ids=m.get("fonti_ids"), documenti_ids=m.get("documenti_ids"))
            vc.check_examined_basis(sub, by_id, docs, sl, errs)
            if m[k].get("status") not in vc.KNOWN:
                items_open = True
            if isinstance(mid, str):
                targets[f"{mid}.{k}"] = m[k].get("status")
    vc.unique_ids(doc["misure"], "misure", errs)

    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    ess = {"misure": targets.get("misure", "DICHIARATO"), "finalita": st["finalita"], "soggetto": st["soggetto"]}
    blocked_data, blocked_fonti = vc.blocked_by(ess, ESSENZIALI)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary="avviso_o_bando")
    if items_open:
        blockers.append("misure con ente, stato dell'avviso, scadenza o identificazione non dichiarati né letti")
    if not blocked_data and not blocked_fonti:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=bool(blocked_data or blocked_fonti), registers=("misure",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_opportunity_finder.py", validate))
