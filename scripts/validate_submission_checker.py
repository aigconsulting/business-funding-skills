#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-submission-checker (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_submission_checker.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto), la lista di controllo pre-invio: ogni controllo (allegato, firma, formato, limite, canale,
dichiarazione) letto SOLO nel testo incollato ed esaminato dell'avviso, con parole e punto, e il riscontro sui file o
testi forniti (riscontrato o non riscontrato con l'evidenza osservata; dichiarato dall'utente; da confermare), documenti,
fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico,
l'assenza di giudizi di prontezza («pronto per l'invio», «controlli superati»), di invii dati per fatti, di promesse di
esito e di conclusioni sull'ammissibilità. NON verifica che la lista comprenda tutti i controlli dell'avviso, che una
firma digitale sia valida né che le fonti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-submission-checker"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto")
ESSENZIALI = ("misura", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI = {"allegato", "firma", "formato", "limite", "canale", "dichiarazione", "altro"}
# Controlli che si riscontrano su un file: la dichiarazione dell'utente li lascia aperti.
SU_FILE = {"allegato", "firma", "formato", "limite", "dichiarazione"}
# Riscontro per controllo (etichette di lavoro) e stati della riga ammessi con ciascuno.
RISCONTRI = {"riscontrato": {"VERIFICATO", "DA_CONFERMARE"}, "non_riscontrato": {"VERIFICATO", "DA_CONFERMARE"},
             "dichiarato": {"DICHIARATO"}, "da_confermare": {"DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"},
             None: {"NON_APPLICABILE"}}
DOC_CATEGORIE = {"file_della_domanda", "comunicazione_ente", "altro"}
FILE_CAT = "file_della_domanda"
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("controlli", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
CTRL_KEYS = {"id", "tipo_controllo", "requisito", "testo_letto", "fonte_id", "riferimento_fonte", "riscontro", "evidenza",
             "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("pronto", "pronta", "ready", "via_libera", "superat", "esito_controll", "inviabil")
EXTRA_MERIT = vc.READY_SENT + vc.ACTION_CLAIM + vc.PROMISE


def lenient(path):
    """Valori dei fatti ed evidenza osservata nei file (nomi di file, estensioni, dimensioni, pagine come si vedono)."""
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
    avviso_read = any(f.get("categoria") == PRIMARY and f.get("examined") is True for f in by_id.values())
    files = {i: d for i, d in docs.items() if d.get("categoria") == FILE_CAT and d.get("fornito") is True}

    rows_open = False
    for i, r in enumerate(doc["controlli"], 1):
        lab = f"controllo {i}"
        if not vc.keys_exact(r, CTRL_KEYS, lab, errs):
            continue
        tipo = r.get("tipo_controllo")
        if tipo not in TIPI:
            errs.append(f"{lab}: tipo_controllo '{tipo}' non ammesso (ammessi: {', '.join(sorted(TIPI))})")
        for k in ("requisito", "testo_letto", "riferimento_fonte"):
            if vc.is_placeholder(r.get(k)):
                errs.append(f"{lab}: {k} reale richiesto (il controllo si legge nel testo incollato dell'avviso: sintesi, "
                            "parole del testo, punto)")
        f = by_id.get(r.get("fonte_id"))
        if f is None:
            errs.append(f"{lab}: fonte_id '{r.get('fonte_id')}' non è l'id di una voce di fonti_da_consultare")
        elif f.get("examined") is not True:
            errs.append(f"{lab}: il controllo si legge solo in un testo incollato ed esaminato: la fonte "
                        f"'{r.get('fonte_id')}' non lo è")
        elif f.get("status") == "CONFLITTO_FONTI":
            errs.append(f"{lab}: la fonte '{r.get('fonte_id')}' è in CONFLITTO_FONTI: il controllo non si legge finché non si "
                        "sa quale testo fa fede")
        ris, s = r.get("riscontro"), r.get("status")
        if ris not in RISCONTRI:
            errs.append(f"{lab}: riscontro '{ris}' non ammesso (ammessi: riscontrato, non_riscontrato, dichiarato, "
                        "da_confermare; null solo con NON_APPLICABILE)")
        elif s not in RISCONTRI[ris]:
            errs.append(f"{lab}: riscontro {ris} con stato {s}: ammessi {', '.join(sorted(RISCONTRI[ris]))}")
        vc.opt_text(r.get("evidenza"), f"{lab}: evidenza", errs)
        vc.check_meta(r, lab, errs, set().union(*RISCONTRI.values()), True, value_needs_value=False)
        ids = vc.check_documenti_ids(r.get("documenti_ids"), docs, lab, errs)
        if ris in ("riscontrato", "non_riscontrato"):
            if r.get("evidenza") is None:
                errs.append(f"{lab}: riscontro {ris}: evidenza dice che cosa si vede nel file fornito (nome, estensione, punto "
                            "del file) o che cosa si è esaminato senza trovarlo")
            if not any(x in files for x in ids):
                errs.append(f"{lab}: riscontro {ris}: documenti_ids indica il file fornito ed esaminato (documento {FILE_CAT} "
                            "fornito); un file citato e non fornito non si riscontra")
            if r.get("examined") is not True:
                errs.append(f"{lab}: riscontro {ris}: il file è esaminato (examined true, source_ref; data_fonte se datato)")
        if ris in ("dichiarato", None) and r.get("evidenza") is not None:
            errs.append(f"{lab}: riscontro {ris or 'null'}: evidenza null (nessun file esaminato)")
        if s not in ("VERIFICATO", "NON_APPLICABILE", "DICHIARATO") or (f is not None and f.get("status") != "VERIFICATO"):
            rows_open = True
        if ris == "dichiarato" and tipo in SU_FILE:
            rows_open = True  # allegati, firme, formati, limiti e dichiarazioni si riscontrano sul file fornito
    vc.unique_ids(doc["controlli"], "controlli", errs)

    targets = dict(st)
    for coll in ("controlli", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    if not blocked_fonti and not avviso_read:
        blocked_fonti = "testo dell'avviso non incollato né esaminato: i controlli non si possono leggere"
        if not blocked_data:
            vc.text_request_question(doc, {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}, errs, "avviso")
    if not avviso_read and doc["controlli"]:
        errs.append("controlli: senza avviso incollato ed esaminato non si elenca alcun controllo (nessun controllo a memoria)")
    if avviso_read and not doc["controlli"]:
        errs.append("controlli: l'avviso è incollato ed esaminato: la lista riporta almeno un controllo letto")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if rows_open:
        blockers.append("controlli da confermare, dichiarati per un elemento da riscontrare sul file o letti in una fonte non "
                        "VERIFICATO")
    if not files:
        blockers.append("nessun file della domanda fornito ed esaminato")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=(), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_submission_checker.py", validate))
