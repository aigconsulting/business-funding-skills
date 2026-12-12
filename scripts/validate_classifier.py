#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-funding-classifier (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_classifier.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, ente erogatore), il regime di aiuto SOLO come dichiarato o letto, i componenti dello strumento con la tipologia
(contributo, prestito agevolato, garanzia, equity, credito d'imposta, accompagnamento, altro) SOLO come dichiarata
dall'utente o letta in un testo incollato, fonti da consultare per categoria, documenti, domande, rinvii e rifiuti,
l'esito determinato dalle regole e, in modo euristico, l'assenza di tipologie e regimi di aiuto decisi dalla skill.
NON classifica lo strumento e NON verifica che le fonti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-funding-classifier"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "ente_erogatore", "regime_indicato")
ESSENZIALI = ("misura", "ente_erogatore")  # in ordine di priorità delle domande (SKILL, «Domande»)
DOC_CATEGORIE = {"term_sheet_o_offerta", "comunicazione_ente", "scheda_informativa_di_terzi", "altro"}
FONTI = {"avviso_o_bando", "pagina_ufficiale_misura"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("componenti", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
COMP_KEYS = {"id", "tipologia", "descrizione", "testo_letto", "fonti_ids", "documenti_ids"} | vc.META


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    allowed_rinvii = (vc.repo_skills(ROOT) if skills is None else set(skills)) - {SELF}
    for k in FATTI:
        allowed = vc.ITEM_STATUSES if k == "regime_indicato" else vc.FACT_STATUSES
        if not vc.check_fact(doc[k], k, errs, allowed):
            return errs
    st = {k: doc[k].get("status") for k in FATTI}
    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], FONTI, errs)
    vc.check_documenti(doc["documenti"], DOC_CATEGORIE, errs)
    docs = vc.doc_index(doc["documenti"])

    comp_open = False
    for i, c in enumerate(doc["componenti"], 1):
        lab = f"componente {i}"
        if not vc.keys_exact(c, COMP_KEYS, lab, errs):
            continue
        t = c.get("tipologia")
        if t is not None and t not in vc.TIPOLOGIE:
            errs.append(f"{lab}: tipologia '{t}' non ammessa (ammesse: {', '.join(sorted(vc.TIPOLOGIE))} oppure null): la skill "
                        "registra solo la tipologia dichiarata o letta")
        vc.opt_text(c.get("descrizione"), f"{lab}: descrizione", errs)
        vc.opt_text(c.get("testo_letto"), f"{lab}: testo_letto", errs)
        if t == "altro" and c.get("descrizione") is None:
            errs.append(f"{lab}: tipologia 'altro' richiede la descrizione con le parole dell'utente o del testo")
        vc.check_meta(c, lab, errs, vc.FACT_STATUSES, t is not None)
        if c.get("testo_letto") is not None and c.get("examined") is not True:
            errs.append(f"{lab}: testo_letto solo da un testo incollato ed esaminato (examined true): le parole di una fonte "
                        "non si scrivono a memoria")
        vc.check_fonti_ids(c.get("fonti_ids"), by_id, lab, errs)
        vc.check_documenti_ids(c.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(c, by_id, docs, lab, errs)
        if c.get("status") not in vc.KNOWN:
            comp_open = True
    vc.unique_ids(doc["componenti"], "componenti", errs)

    targets = dict(st)
    for coll in ("componenti", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    blockers = []
    known_st = {k: ("DICHIARATO" if v == "NON_APPLICABILE" and k == "regime_indicato" else v) for k, v in st.items()}
    vc.common_blockers(doc, known_st, FONTI, blockers)
    if comp_open:
        blockers.append("componenti con tipologia non dichiarata né letta, da confermare o in conflitto")
    if not blocked_data and not blocked_fonti:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
        if not doc["componenti"]:
            errs.append("componenti: la scheda operativa ha almeno un componente (anche MANCANTE, con le parole dell'utente)")
    vc.check_blocked_sheet(doc, errs, blocked=bool(blocked_data or blocked_fonti), registers=("componenti",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_classifier.py", validate))
