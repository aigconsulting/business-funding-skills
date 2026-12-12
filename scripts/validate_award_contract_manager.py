#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-award-contract-manager (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_award_contract_manager.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(atto, soggetto), il registro delle clausole dell'atto di concessione o del contratto (scadenze, garanzie, condizioni
sospensive, vincoli, obblighi di comunicazione e di rendicontazione, erogazioni, revoca o risoluzione) LETTE nel testo
incollato ed esaminato con parole e punto, o dichiarate dall'utente (aperte), il termine COME SCRITTO (mai calcolato),
documenti, fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo
euristico, l'assenza di interpretazioni giuridiche, giudizi sulle clausole, inviti a firmare o accettare, firme o
accettazioni date per fatte e promesse di esito. NON verifica che il registro comprenda tutte le clausole e NON verifica
che il testo dica quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-award-contract-manager"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("atto", "soggetto")
ESSENZIALI = ("atto", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI = {"scadenza", "garanzia", "condizione_sospensiva", "vincolo", "obbligo_di_comunicazione",
        "obbligo_di_rendicontazione", "erogazione", "revoca_o_risoluzione", "altro"}
DOC_CATEGORIE = {"comunicazione_ente", "documento_di_garanzia", "documento_interno", "altro"}
FONTI = {"atto_o_contratto", "allegati_e_rettifiche"}
PRIMARY = "atto_o_contratto"
EXTERNAL = ("eu-funding-skills",)
# Una voce si registra perché letta o dichiarata: la skill non apre voci MANCANTE.
ITEM_STATUSES = vc.ITEM_STATUSES - {"MANCANTE"}
LISTS = ("clausole", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
CL_KEYS = {"id", "tipo_clausola", "descrizione", "testo_letto", "riferimento_fonte", "termine", "fonti_ids",
           "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("interpret", "accett", "firmat", "sottoscri", "validit", "rischio", "perfezionat", "efficaci",
                   "vessator", "negozia")
EXTRA_MERIT = vc.LEGAL_READING + vc.ACTION_CLAIM + vc.PROMISE + [
    # firma, perfezionamento o efficacia non si inferiscono: si leggono nell'atto o si dichiarano
    r"\b(?:è|sono|risulta|risultano)\s+(?:stat[oaie]\s+|già\s+)?(?:perfezionat\w+|efficac[ei]|in\s+vigore|esecutiv\w+|"
    r"firmat\w+|sottoscritt\w+|accettat\w+)\b",
]


def lenient(path):
    """Valori dei fatti e termine della clausola come scritto (anche con giorni, mesi, anni o importi)."""
    return vc.is_value_path(path) or path.endswith("/termine")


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
    atto_read = any(f.get("categoria") == PRIMARY and f.get("examined") is True for f in by_id.values())

    open_items, targets = False, dict(st)
    for i, c in enumerate(doc["clausole"], 1):
        lab = f"clausola {i}"
        if not vc.keys_exact(c, CL_KEYS, lab, errs):
            continue
        if c.get("tipo_clausola") not in TIPI:
            errs.append(f"{lab}: tipo_clausola '{c.get('tipo_clausola')}' non ammesso (ammessi: {', '.join(sorted(TIPI))})")
        if vc.is_placeholder(c.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (sintesi neutra della clausola, senza interpretazione)")
        for k in ("testo_letto", "riferimento_fonte", "termine"):
            vc.opt_text(c.get(k), f"{lab}: {k}", errs)
        vc.check_meta(c, lab, errs, ITEM_STATUSES, True, value_needs_value=False)
        vc.check_fonti_ids(c.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(c.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(c, by_id, docs, lab, errs)
        vc.check_read_point(c, lab, errs)
        vc.check_as_written(c, "termine", lab, errs)
        s = c.get("status")
        if s in ("CONFLITTO_FONTI", "NON_APPLICABILE") and c.get("termine") is not None:
            errs.append(f"{lab}: {s}: termine null (ciò che ciascun testo riporta sta in fonti[].riportato)")
        if s not in ("VERIFICATO", "NON_APPLICABILE"):
            open_items = True  # una clausola si chiude solo letta nel testo incollato (o non applicabile per dichiarazione)
        if isinstance(c.get("id"), str):
            targets.setdefault(c["id"], s)
    vc.unique_ids(doc["clausole"], "clausole", errs)

    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    if not blocked_fonti and not atto_read:
        blocked_fonti = "testo dell'atto o del contratto non incollato né esaminato: le clausole non si possono leggere"
        if not blocked_data:
            vc.text_request_question(doc, {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}, errs,
                                     "atto o contratto")
    if atto_read and not doc["clausole"]:
        errs.append("clausole: l'atto è incollato ed esaminato: il registro riporta almeno una clausola letta")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if open_items:
        blockers.append("clausole dichiarate e non lette, da confermare o in conflitto")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("clausole",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_award_contract_manager.py", validate))
