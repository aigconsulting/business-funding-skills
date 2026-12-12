#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-soft-loans (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_soft_loans.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto), la scheda del prestito agevolato: condizioni (spese finanziabili, importi minimo e massimo, quota
agevolata e quota bancaria, tassi, durata, preammortamento, rimborso, garanzie, commissioni, gestore, regime, cumulo,
erogazione, revoca) LETTE nel testo incollato ed esaminato dell'avviso con parole e punto, o dichiarate dall'utente
(aperte), con il valore COME SCRITTO; l'aritmetica sui soli valori dichiarati o letti, ricalcolata, dichiarata come tale e
senza tassi; documenti, fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e,
in modo euristico, l'assenza di rate, piani di ammortamento, interessi, costi o risparmi calcolati, di prestiti dati per
approvati, di giudizi di convenienza e di promesse di esito. NON verifica che la scheda comprenda tutte le condizioni
dell'avviso né che il testo dica quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-soft-loans"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto")
ESSENZIALI = ("misura", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
VOCI = {"spese_finanziabili", "importo_minimo", "importo_massimo", "quota_agevolata", "quota_bancaria", "tasso_agevolato",
        "tasso_di_riferimento", "durata", "preammortamento", "modalita_di_rimborso", "garanzie_richieste",
        "commissioni_e_costi", "contributo_abbinato", "gestore_o_intermediario", "regime_di_aiuto", "cumulo", "erogazione",
        "revoca_e_decadenza", "altro"}
# I tassi non entrano nell'aritmetica: nessun interesse, rata o costo calcolato.
TASSI = ("tasso_agevolato", "tasso_di_riferimento")
UNITA_PER_VOCE = {"tasso_agevolato": {"percentuale", "altro"}, "tasso_di_riferimento": {"percentuale", "altro"},
                  "importo_minimo": {"euro", "altro"}, "importo_massimo": {"euro", "altro"},
                  "durata": {"mesi", "anni", "altro"}, "preammortamento": {"mesi", "anni", "altro"}}
DOC_CATEGORIE = {"offerta_o_delibera_bancaria", "preventivo_o_piano_spese", "comunicazione_ente_o_gestore",
                 "documento_interno", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("condizioni", "aritmetica", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
EXTRA_KEY_PARTS = ("piano_di_ammortamento", "ammortamento_calcolat", "risparmi", "costo_effettivo", "taeg", "simulaz",
                   "importo_rata", "rata_calcolat", "interessi_calcolat", "approvat", "deliberat")
EXTRA_MERIT = vc.LOAN_CALC + vc.GRANT_ACQUIRED + vc.PROMISE + vc.TIME_FORECAST + [
    # il massimo dell'avviso non è un prestito approvato; l'istruttoria della banca o del gestore non si presume
    r"\b(?:prestito|finanziamento|mutuo)\s+(?:è\s+|risulta\s+|sarà\s+|viene\s+)?(?:già\s+)?(?:approvat\w+|concess\w+|"
    r"deliberat\w+|accordat\w+|ottenut\w+|garantit\w+|assicurat\w+)\b",
    r"\b(?:la\s+banca|il\s+gestore|l'\s*ente)\s+(?:approverà|concederà|delibererà|erogherà|accorderà|finanzierà)\b",
]


def lenient(path):
    """Valori dei fatti e valore della condizione come scritto (importi, tassi, durate come letti o detti)."""
    return vc.is_value_path(path) or path.endswith("/valore") or path.endswith("/unita")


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
    avviso_read = any(f.get("categoria") == PRIMARY and f.get("examined") is True for f in by_id.values())

    open_items, item_targets, valori = vc.check_voci(doc["condizioni"], VOCI, by_id, docs, errs, numbers=True)
    for i, c in enumerate(doc["condizioni"], 1):
        if isinstance(c, dict) and c.get("voce") in UNITA_PER_VOCE and c.get("unita") is not None \
                and c.get("unita") not in UNITA_PER_VOCE[c["voce"]]:
            errs.append(f"condizione {i}: voce {c['voce']} con unita '{c.get('unita')}': ammesse "
                        f"{', '.join(sorted(UNITA_PER_VOCE[c['voce']]))} (importi, tassi e durate sono voci distinte)")
    vc.check_aritmetica_dichiarata(doc["aritmetica"], valori, errs, excluded_voci=TASSI)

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
    if not blocked_fonti and not avviso_read:
        blocked_fonti = "testo dell'avviso non incollato né esaminato: le condizioni del prestito non si possono leggere"
        if not blocked_data:
            vc.text_request_question(doc, {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}, errs, "avviso")
    if avviso_read and not doc["condizioni"]:
        errs.append("condizioni: l'avviso è incollato ed esaminato: la scheda riporta almeno una condizione letta")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if open_items:
        blockers.append("condizioni dichiarate e non lette, da confermare o in conflitto")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("condizioni",), categories=FONTI)
    if blocked and doc["aritmetica"]:
        errs.append("aritmetica: nessuna operazione in una scheda bloccata")
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_soft_loans.py", validate))
