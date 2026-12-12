#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-startup-incubation (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_startup_incubation.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(programmi, soggetto), il registro dei programmi di incubazione o accelerazione (tipo solo come dichiarato o letto) e
delle loro condizioni (servizi, contributo in denaro, equity richiesta, costi, durata, sede, stadio, requisiti, finestra
di candidatura, selezione, proprietà intellettuale, esclusiva, obblighi, impegno) LETTE nel testo incollato ed
esaminato del regolamento con parole e punto, o dichiarate dall'utente (aperte), con il valore COME SCRITTO; il rinvio
per nome a business-venture-capital quando un programma chiede equity; documenti, fonti da consultare per categoria,
domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di giudizi sull'opportunità
o sulla convenienza del programma, di candidature date per inviate e di promesse di selezione. NON verifica che il
registro comprenda tutte le condizioni né che il testo dica quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-startup-incubation"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("soggetto",)
ESSENZIALI = ("programmi", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI_PROGRAMMA = {"pre_incubazione", "incubazione", "accelerazione", "altro"}
VOCI = {"servizi_offerti", "contributo_in_denaro", "equity_richiesta", "corrispettivo_o_costo", "durata", "sede_richiesta",
        "stadio_richiesto", "requisiti_di_accesso", "finestra_di_candidatura", "modalita_di_selezione",
        "proprieta_intellettuale", "esclusiva", "obblighi_di_rendicontazione", "impegno_richiesto", "altro"}
EQUITY = "equity_richiesta"
VC_SKILL = "business-venture-capital"
DOC_CATEGORIE = {"accordo_di_incubazione_o_accelerazione", "comunicazione_del_programma", "documento_interno", "altro"}
FONTI = {"regolamento_del_programma", "allegati_e_rettifiche"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("programmi", "condizioni", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
PROG_KEYS = {"id", "nome", "tipo_programma", "descrizione", "fonti_ids", "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("opportunit", "adatt", "vale_la_pena", "candidatura_inviat", "selezione_prevista", "probabilit")
EXTRA_MERIT = vc.OPPORTUNITY_JUDGEMENT + vc.PROMISE + vc.TIME_FORECAST + vc.ACTION_CLAIM + vc.READY_SENT + [
    # nessuna promessa di selezione o di ammissione al programma
    r"\b(?:sarete|sarai|saremo|verrete|verrai|verremo)\s+(?:sicuramente\s+|certamente\s+)?(?:selezionat\w+|ammess\w+|"
    r"accettat\w+|scelt\w+)\b|\b(?:selezione|ammissione)\s+(?:garantit\w+|assicurat\w+|cert[oa]|sicur[oa]|probabil\w+)\b",
]


def lenient(path):
    """Valori dei fatti e valore della condizione come scritto (importi, quote, durate, finestre come letti o detti)."""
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
    if doc["programmi"] == []:
        targets["programmi"] = "MANCANTE"  # nessun programma citato o letto: dato essenziale aperto
    open_items, programmi = False, {}
    for i, p in enumerate(doc["programmi"], 1):
        lab = f"programma {i}"
        if not vc.keys_exact(p, PROG_KEYS, lab, errs):
            continue
        vc.opt_text(p.get("nome"), f"{lab}: nome", errs)
        if vc.is_placeholder(p.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (il programma con le parole dell'utente o del testo, senza giudizi)")
        if p.get("tipo_programma") is not None and p.get("tipo_programma") not in TIPI_PROGRAMMA:
            errs.append(f"{lab}: tipo_programma '{p.get('tipo_programma')}' non ammesso (ammessi: "
                        f"{', '.join(sorted(TIPI_PROGRAMMA))} oppure null)")
        vc.check_meta(p, lab, errs, vc.FACT_STATUSES - {"MANCANTE"}, p.get("nome") is not None, identity=True)
        vc.check_fonti_ids(p.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(p.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(p, by_id, docs, lab, errs)
        if p.get("status") not in vc.KNOWN:
            open_items = True
        if isinstance(p.get("id"), str):
            programmi[p["id"]] = p
            targets.setdefault(p["id"], p.get("status"))
    vc.unique_ids(doc["programmi"], "programmi", errs)

    cond_open, cond_targets, _ = vc.check_voci(doc["condizioni"], VOCI, by_id, docs, errs,
                                               parent=("programma_id", programmi))
    open_items = open_items or cond_open
    for k, v in cond_targets.items():
        targets.setdefault(k, v)
    equity = any(isinstance(c, dict) and c.get("voce") == EQUITY and c.get("status") != "NON_APPLICABILE"
                 for c in doc["condizioni"])
    vc.check_rinvio_required(doc, VC_SKILL, equity, errs, "un programma chiede una partecipazione al capitale (equity)")
    with_conditions = {c.get("programma_id") for c in doc["condizioni"] if isinstance(c, dict)}
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    ess = {"programmi": targets.get("programmi", "DICHIARATO"), "soggetto": st["soggetto"]}
    blocked_data, blocked_fonti = vc.blocked_by(ess, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if open_items:
        blockers.append("programmi o condizioni dichiarati e non letti, da confermare o in conflitto")
    if any(pid not in with_conditions for pid in programmi):
        blockers.append("programmi senza alcuna condizione letta o dichiarata")
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("programmi", "condizioni"), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_startup_incubation.py", validate))
