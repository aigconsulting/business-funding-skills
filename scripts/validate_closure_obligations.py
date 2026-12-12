#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-closure-obligations (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_closure_obligations.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(operazione, soggetto) e l'evento di chiusura come dichiarato o letto, il registro degli obblighi dopo la chiusura
(mantenimento, conservazione dei documenti, divieti, controlli, comunicazioni, restituzioni) SOLO letti in un testo
incollato ed esaminato con parole e punto, o dichiarati dall'utente (aperti), il periodo SOLO come letto (i suoi numeri
compaiono nel testo letto: nessun termine calcolato né data di fine ricavata), documenti, fonti da consultare per
categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di stime del
rischio di revoca o di recupero, di date di fine calcolate, di previsioni e di azioni date per fatte. NON verifica che il
registro comprenda tutti gli obblighi e NON verifica che le fonti dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-closure-obligations"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("operazione", "soggetto", "evento_di_chiusura")
ESSENZIALI = ("operazione", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI = {"mantenimento", "conservazione_documenti", "divieto", "controlli", "comunicazione", "restituzione_o_rimborso",
        "altro"}
DOC_CATEGORIE = {"atto_di_saldo_o_liquidazione", "quietanza_o_estinzione", "comunicazione_ente", "documento_interno", "altro"}
FONTI = {"avviso_o_bando", "atto_o_contratto", "allegati_e_rettifiche"}
EXTERNAL = ("eu-funding-skills",)
# Una voce si registra perché letta o dichiarata: la skill non apre voci MANCANTE.
ITEM_STATUSES = vc.ITEM_STATUSES - {"MANCANTE"}
LISTS = ("obblighi", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
OB_KEYS = {"id", "tipo_obbligo", "descrizione", "testo_letto", "riferimento_fonte", "periodo", "fonti_ids",
           "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("rischio", "revoca_prob", "data_fine", "fine_periodo", "scadenza_obbligo", "liberat", "svincol")
EXTRA_MERIT = vc.RISK_ESTIMATE + vc.TIME_FORECAST + vc.ACTION_CLAIM + vc.PROMISE
# Data di fine di un obbligo ricavata dalla skill («il vincolo cessa il 15 giugno 2032», «fino al 2032»): ammessa solo
# nel periodo come letto, nel valore di un fatto e nelle parole citate.
END_DATE_RE = re.compile(r"\b(?:cessa|cesserà|termina|terminerà|scade|si\s+estingue|si\s+estinguerà|finisce|finirà|decade|"
                         r"decadrà)\s+(?:il|nel|al|a)\s+\d|\bfino\s+al(?:l')?\s*\d|\b(?:liber[io]|svincolat\w+)\s+(?:dal|dai|"
                         r"dall')\s*\w+\s+(?:dal|nel|al)\s+\d", re.I)


def lenient(path):
    """Valori dei fatti e periodo dell'obbligo come scritto (anche con anni, mesi o giorni)."""
    return vc.is_value_path(path) or path.endswith("/periodo")


def end_date_check(path, s):
    if lenient(path):
        return None
    if END_DATE_RE.search(vc.strip_user_quotes(s)):
        return (f"data di fine di un obbligo ricavata dalla skill in {path}: il periodo si riporta come scritto nel campo "
                f"periodo, mai convertito in una data: '{s[:60]}'")
    return None


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, extra_key_parts=EXTRA_KEY_PARTS, extra_merit=EXTRA_MERIT, lenient=lenient,
                              extra_text_checks=(end_date_check,))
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

    open_items, targets = False, dict(st)
    for i, o in enumerate(doc["obblighi"], 1):
        lab = f"obbligo {i}"
        if not vc.keys_exact(o, OB_KEYS, lab, errs):
            continue
        if o.get("tipo_obbligo") not in TIPI:
            errs.append(f"{lab}: tipo_obbligo '{o.get('tipo_obbligo')}' non ammesso (ammessi: {', '.join(sorted(TIPI))})")
        if vc.is_placeholder(o.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (sintesi neutra dell'obbligo)")
        for k in ("testo_letto", "riferimento_fonte", "periodo"):
            vc.opt_text(o.get(k), f"{lab}: {k}", errs)
        vc.check_meta(o, lab, errs, ITEM_STATUSES, True, value_needs_value=False)
        vc.check_fonti_ids(o.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(o.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(o, by_id, docs, lab, errs)
        vc.check_read_point(o, lab, errs)
        if o.get("periodo") is not None and o.get("examined") is not True:
            errs.append(f"{lab}: periodo solo come letto in un testo incollato ed esaminato (un obbligo dichiarato ha periodo "
                        "null: il periodo si chiede con il testo)")
        vc.check_as_written(o, "periodo", lab, errs)
        if o.get("status") not in ("VERIFICATO", "NON_APPLICABILE"):
            open_items = True  # un obbligo si chiude solo letto nel testo incollato (o non applicabile per dichiarazione)
        if isinstance(o.get("id"), str):
            targets.setdefault(o["id"], o.get("status"))
    vc.unique_ids(doc["obblighi"], "obblighi", errs)

    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc, sections=("obblighi",))
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if not any_read:
        blockers.append("nessun testo incollato da cui leggere obblighi e periodi")
    elif not doc["obblighi"]:
        errs.append("obblighi: un testo è incollato ed esaminato: il registro riporta almeno un obbligo letto (o dichiara "
                    "NON_APPLICABILE la fonte che non ne contiene)")
    if open_items:
        blockers.append("obblighi dichiarati e non letti, da confermare o in conflitto")
    if not doc["obblighi"]:
        blockers.append("nessun obbligo letto o dichiarato")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("obblighi",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_closure_obligations.py", validate))
