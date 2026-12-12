#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-investment-readiness (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_investment_readiness.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(operazione, soggetto), l'elenco degli elementi di preparazione per gli investitori (per area; letti nella richiesta
incollata dell'investitore con parole e punto, dichiarati dall'utente o proposti dalla skill senza valori) con il
riscontro sui documenti forniti (presente, assente, da confermare: etichette di lavoro mappate sugli stati), documenti,
fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico,
l'assenza di punteggi o livelli di prontezza, di giudizi di investibilità o di qualità, di valutazioni calcolate, di
invii agli investitori e di promesse di esito. NON verifica che l'elenco comprenda tutto ciò che un investitore chiederà
né che i documenti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-investment-readiness"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("operazione", "soggetto")
ESSENZIALI = ("operazione", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
AREE = {"societario", "cap_table", "bilanci_e_dati_contabili", "piano_e_proiezioni", "metriche", "prodotto_e_tecnologia",
        "proprieta_intellettuale", "team_e_organizzazione", "contratti_rilevanti", "privacy_e_dati", "presentazione",
        "data_room", "altro"}
# Riscontro per elemento (etichette di lavoro) e stati ammessi con ciascuno.
RISCONTRI = {"presente": {"VERIFICATO", "DA_CONFERMARE"},
             "assente": {"VERIFICATO", "DA_CONFERMARE", "DICHIARATO"},
             "da_confermare": {"DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"},
             None: {"NON_APPLICABILE", "PROPOSTA"}}
DOCUMENTALI = {"presente", "assente"}
# Un'assenza dichiarata dall'utente («il business plan non c'è ancora») chiude la voce.
CHIUSE = {("assente", "DICHIARATO")}
DOC_CATEGORIE = {"statuto_e_atti_societari", "cap_table", "bilancio_o_situazione_contabile", "business_plan_o_proiezioni",
                 "presentazione_o_pitch", "report_di_metriche", "contratto", "documento_proprieta_intellettuale",
                 "documento_privacy", "documento_interno", "altro"}
FONTI = {"richiesta_dell_investitore"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("elementi", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
EXTRA_KEY_PARTS = ("readiness", "investibil", "pronto", "pronta", "livello", "maturita", "priorit", "gap_score",
                   "valutazione_impresa", "inviat")
EXTRA_MERIT = (vc.READINESS_SCORE + vc.QUALITY + vc.VALUATION_CALC + vc.INVESTOR_COMMITMENT + vc.ACTION_CLAIM
               + vc.PROMISE)


def lenient(path):
    """Valori dei fatti ed evidenza osservata nei documenti (pagine, fogli, date e importi come si vedono)."""
    return vc.is_value_path(path) or path.endswith("/evidenza")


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

    open_items, item_targets, _ = vc.check_riscontri(doc["elementi"], AREE, RISCONTRI, DOCUMENTALI, by_id, docs, FONTI, errs,
                                                     label="elemento", closed_pairs=CHIUSE)
    targets = dict(st)
    for k, v in item_targets.items():
        targets.setdefault(k, v)
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if open_items:
        blockers.append("elementi proposti e non riscontrati, dichiarati presenti senza documento, da confermare o in conflitto")
    if not doc["elementi"]:
        blockers.append("nessun elemento in elenco")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    else:
        vc.check_no_skill_items_when_blocked(doc["elementi"], "elemento", errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("elementi",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_investment_readiness.py", validate))
