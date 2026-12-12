#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-grants (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_grants.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto), la scheda della misura a contributo: condizioni (spese, intensità, regime, cumulo, anticipazioni,
erogazioni, rendicontazione, mantenimento, revoca; stanziamento, massimo per impresa e costo ammissibile come voci
distinte) LETTE nel testo incollato ed esaminato dell'avviso con parole e punto, o dichiarate dall'utente (aperte), con il
valore COME SCRITTO; l'aritmetica sui soli valori dichiarati o letti, ricalcolata e dichiarata come tale; documenti, fonti
da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza
di contributi calcolati come spettanti o dati per acquisiti, di giudizi di ammissibilità o convenienza e di promesse di
esito. NON verifica che la scheda comprenda tutte le condizioni dell'avviso né che il testo dica quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-grants"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto")
ESSENZIALI = ("misura", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
VOCI = {"stanziamento_complessivo", "massimo_per_impresa", "intensita_di_aiuto", "costo_ammissibile", "spese_ammissibili",
        "periodo_di_ammissibilita_delle_spese", "regime_di_aiuto", "cumulo", "anticipazione", "erogazioni_e_liquidita",
        "rendicontazione", "mantenimento", "revoca_e_recupero", "altro"}
# Voci distinte con la loro unità: un'intensità non è un importo, un importo non è un'intensità.
UNITA_PER_VOCE = {"intensita_di_aiuto": {"percentuale", "altro"},
                  "stanziamento_complessivo": {"euro", "altro"}, "massimo_per_impresa": {"euro", "altro"},
                  "costo_ammissibile": {"euro", "altro"}}
DOC_CATEGORIE = {"preventivo_o_piano_spese", "provvedimento_di_concessione", "comunicazione_ente", "documento_interno", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("condizioni", "aritmetica", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
EXTRA_KEY_PARTS = ("acquisit", "spettant", "ottenibil", "contributo_calcolat", "maturat")
EXTRA_MERIT = vc.GRANT_ACQUIRED + vc.PROMISE + vc.TIME_FORECAST


def lenient(path):
    """Valori dei fatti e valore della condizione come scritto (importi, percentuali, termini come letti o detti)."""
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
                        f"{', '.join(sorted(UNITA_PER_VOCE[c['voce']]))} (stanziamento, massimo per impresa, costo "
                        "ammissibile e intensità sono voci distinte)")
    vc.check_aritmetica_dichiarata(doc["aritmetica"], valori, errs)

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
        blocked_fonti = "testo dell'avviso non incollato né esaminato: le condizioni della misura non si possono leggere"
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
    sys.exit(vc.run_cli(sys.argv, "validate_grants.py", validate))
