#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-investment-due-diligence (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_investment_due_diligence.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(operazione, soggetto, prospettiva), la lista di controllo di due diligence per area (controlli letti nella richiesta
documentale incollata con parole e punto, dichiarati dall'utente o proposti dalla skill senza valori) con il riscontro
sui documenti forniti (riscontrato, non riscontrato, difforme, dichiarato, da confermare: etichette di lavoro mappate
sugli stati; l'assenza di prova non è una prova contraria), documenti, fonti da consultare per categoria, domande,
rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di conclusioni su rischio, valore o
idoneità dell'investimento, di gravità dei riscontri, di interpretazioni giuridiche, di valutazioni calcolate e di
inviti a procedere. NON verifica che la lista comprenda tutti i controlli necessari né che i documenti dicano quanto
riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-investment-due-diligence"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("operazione", "soggetto", "prospettiva")
ESSENZIALI = ("operazione", "soggetto", "prospettiva")  # in ordine di priorità delle domande (SKILL, «Domande»)
PROSPETTIVE = {"impresa_oggetto_dell_investimento", "investitore"}
AREE = {"societario", "cap_table_e_strumenti", "governance_e_patti", "contratti", "proprieta_intellettuale",
        "dati_e_privacy", "sicurezza_informatica", "lavoro", "finanza_e_contabilita", "fiscale", "contenziosi",
        "autorizzazioni_e_regolatorio", "mercato_e_commerciale", "term_sheet_e_accordi", "altro"}
# Riscontro per controllo (etichette di lavoro) e stati ammessi con ciascuno.
RISCONTRI = {"riscontrato": {"VERIFICATO", "DA_CONFERMARE"},
             "non_riscontrato": {"VERIFICATO", "DA_CONFERMARE"},
             "difforme": {"CONFLITTO_FONTI", "DA_CONFERMARE"},
             "dichiarato": {"DICHIARATO"},
             "da_confermare": {"DA_CONFERMARE", "NON_VERIFICABILE"},
             None: {"NON_APPLICABILE", "PROPOSTA"}}
DOCUMENTALI = {"riscontrato", "non_riscontrato"}
DOC_CATEGORIE = {"atto_costitutivo_e_statuto", "libro_soci_o_cap_table", "patti_parasociali",
                 "bilancio_o_situazione_contabile", "contratto", "documento_proprieta_intellettuale",
                 "documento_privacy_e_sicurezza", "documento_lavoro", "documento_fiscale", "documento_contenzioso",
                 "autorizzazione_o_certificato", "business_plan_o_presentazione", "term_sheet", "altro"}
FONTI = {"richiesta_documentale"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("controlli", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
EXTRA_KEY_PARTS = ("severit", "rischio", "criticit", "red_flag", "materialit", "rilievo", "valore_impresa", "interpret",
                   "esito_dd", "semaforo", "gravit")
EXTRA_MERIT = (vc.DD_CONCLUSION + vc.VALUATION_CALC + vc.LEGAL_READING + vc.RISK_ESTIMATE + vc.QUALITY
               + vc.INVESTOR_COMMITMENT + vc.ACTION_CLAIM + vc.PROMISE)


def lenient(path):
    """Valori dei fatti ed evidenza osservata nei documenti (pagine, voci, articoli, importi come si vedono)."""
    return vc.is_value_path(path) or path.endswith("/evidenza")


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, extra_key_parts=EXTRA_KEY_PARTS, extra_merit=EXTRA_MERIT, lenient=lenient)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    allowed_rinvii = (vc.repo_skills(ROOT) if skills is None else set(skills)) - {SELF}
    for k in FATTI:
        if not vc.check_fact(doc[k], k, errs, enum=PROSPETTIVE if k == "prospettiva" else None):
            return errs
    st = {k: doc[k].get("status") for k in FATTI}
    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], FONTI, errs)
    vc.check_documenti(doc["documenti"], DOC_CATEGORIE, errs)
    docs = vc.doc_index(doc["documenti"])

    open_items, item_targets, index = vc.check_riscontri(doc["controlli"], AREE, RISCONTRI, DOCUMENTALI, by_id, docs, FONTI,
                                                         errs, label="controllo")
    for i, r in enumerate(doc["controlli"], 1):
        if isinstance(r, dict) and r.get("riscontro") == "difforme" and r.get("status") == "DA_CONFERMARE" \
                and not (r.get("evidenza") or "").strip():
            errs.append(f"controllo {i}: riscontro difforme da confermare: evidenza dice che cosa riporta il documento "
                        "esaminato e con che cosa differisce (senza giudizio)")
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
        blockers.append("controlli proposti e non riscontrati, dichiarati, da confermare o difformi fra documenti")
    if not doc["controlli"]:
        blockers.append("nessun controllo in lista")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    else:
        vc.check_no_skill_items_when_blocked(doc["controlli"], "controllo", errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("controlli",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_investment_due_diligence.py", validate))
