#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-venture-capital (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_venture_capital.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(investitori, soggetto), il registro dei contatti con gli investitori (tipo e fase del contatto solo come dichiarati o
letti; lettera di interesse e term sheet collegati al loro documento) e le condizioni del term sheet o della
documentazione del fondo (valutazione, quota, strumento, clausole, mandato) LETTE nel testo incollato ed esaminato con
parole e punto, o dichiarate dall'utente (aperte), con il valore COME SCRITTO; documenti, fonti da consultare per
categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di interesse
dell'investitore dato per impegno, di round dati per chiusi, di valutazioni, diluizioni o multipli calcolati, di
interpretazioni delle clausole, di giudizi di compatibilità o di opportunità e di promesse di esito. NON verifica che il
registro comprenda tutte le clausole né che il testo dica quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-venture-capital"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("soggetto",)
ESSENZIALI = ("investitori", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI_INVESTITORE = {"fondo_di_venture_capital", "corporate_venture_capital", "business_angel_o_club",
                    "fondo_pubblico_o_di_coinvestimento", "piattaforma_di_crowdfunding", "acceleratore_con_investimento",
                    "altro"}
FASI = {"primo_contatto", "incontro", "richiesta_di_documenti", "lettera_di_interesse", "term_sheet_ricevuto", "altro"}
# Fasi che poggiano su un documento dell'investitore: il contatto lo collega (citato o fornito).
FASE_DOC = {"lettera_di_interesse": "lettera_di_interesse", "term_sheet_ricevuto": "term_sheet"}
VOCI = {"importo_dell_investimento", "valutazione_pre_money", "valutazione_post_money", "quota_di_capitale",
        "strumento_di_investimento", "liquidazione_preferenziale", "anti_diluizione", "diritti_di_governance",
        "diritti_di_veto", "trascinamento_e_covendita", "prelazione_e_gradimento", "vesting_e_lock_up",
        "piano_di_incentivazione", "esclusiva", "condizioni_sospensive", "spese_e_costi", "ticket_indicato",
        "settori_e_stadio_indicati", "area_geografica_indicata", "altro"}
DOC_CATEGORIE = {"term_sheet", "lettera_di_interesse", "comunicazione_dell_investitore", "cap_table_o_patti",
                 "documento_interno", "altro"}
FONTI = {"documentazione_del_fondo"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("investitori", "condizioni", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
INV_KEYS = {"id", "nome", "tipo_investitore", "fase_del_contatto", "descrizione", "fonti_ids", "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("impegn", "commitment", "diluizion", "valutazione_calcolat", "valore_impresa", "interpret",
                   "compatibil", "probabilit", "chiusura_round")
EXTRA_MERIT = (vc.INVESTOR_COMMITMENT + vc.VALUATION_CALC + vc.LEGAL_READING + vc.ACTION_CLAIM + vc.PROMISE
               + vc.OPPORTUNITY_JUDGEMENT + vc.TIME_FORECAST + [
                   # nessun giudizio di compatibilità con il mandato o la tesi dell'investitore
                   r"\b(?:compatibil\w+|coerent\w+|in\s+linea|allineat\w+)\s+(?:con\s+)?(?:il\s+|la\s+)?(?:mandato|tesi|"
                   r"politica\s+di\s+investimento|strategia\s+del\s+fondo)",
                   r"\b(?:mandato|tesi)\s+(?:è\s+|risulta\s+)?(?:compatibil\w+|coerent\w+|adatt\w+|allineat\w+)",
               ])


def lenient(path):
    """Valori dei fatti e valore della condizione come scritto (importi, quote, valutazioni, durate come letti o detti)."""
    return vc.is_value_path(path) or path.endswith("/valore")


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

    targets = dict(st)
    if doc["investitori"] == []:
        targets["investitori"] = "MANCANTE"  # nessun investitore citato o letto: dato essenziale aperto
    open_items, investitori = False, {}
    for i, inv in enumerate(doc["investitori"], 1):
        lab = f"investitore {i}"
        if not vc.keys_exact(inv, INV_KEYS, lab, errs):
            continue
        vc.opt_text(inv.get("nome"), f"{lab}: nome", errs)
        if vc.is_placeholder(inv.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (il contatto con le parole dell'utente o del documento, senza giudizi)")
        for k, allowed in (("tipo_investitore", TIPI_INVESTITORE), ("fase_del_contatto", FASI)):
            if inv.get(k) is not None and inv.get(k) not in allowed:
                errs.append(f"{lab}: {k} '{inv.get(k)}' non ammesso (ammessi: {', '.join(sorted(allowed))} oppure null)")
        vc.check_meta(inv, lab, errs, vc.FACT_STATUSES - {"MANCANTE"}, inv.get("nome") is not None)
        vc.check_fonti_ids(inv.get("fonti_ids"), by_id, lab, errs, required=False)
        ids = vc.check_documenti_ids(inv.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(inv, by_id, docs, lab, errs)
        cat = FASE_DOC.get(inv.get("fase_del_contatto"))
        if cat and not any(docs.get(x, {}).get("categoria") == cat for x in ids):
            errs.append(f"{lab}: fase {inv.get('fase_del_contatto')}: documenti_ids collega il documento ({cat}), citato o "
                        "fornito; l'interesse dell'investitore non è un impegno e si registra come scritto")
        if inv.get("status") not in vc.KNOWN:
            open_items = True
        if isinstance(inv.get("id"), str):
            investitori[inv["id"]] = inv
            targets.setdefault(inv["id"], inv.get("status"))
    vc.unique_ids(doc["investitori"], "investitori", errs)

    cond_open, cond_targets, _ = vc.check_voci(doc["condizioni"], VOCI, by_id, docs, errs,
                                               parent=("investitore_id", investitori))
    open_items = open_items or cond_open
    for k, v in cond_targets.items():
        targets.setdefault(k, v)
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    ess = {"investitori": targets.get("investitori", "DICHIARATO"), "soggetto": st["soggetto"]}
    blocked_data, blocked_fonti = vc.blocked_by(ess, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if open_items:
        blockers.append("contatti o condizioni dichiarati e non letti, da confermare o in conflitto")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("investitori", "condizioni"), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_venture_capital.py", validate))
