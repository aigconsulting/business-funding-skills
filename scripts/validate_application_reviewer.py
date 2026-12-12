#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-application-reviewer (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_application_reviewer.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, bozza), i riscontri elemento per elemento: l'elemento letto SOLO nel testo incollato ed esaminato dell'avviso (con
parole e punto), il riscontro presente, assente o da confermare nella bozza incollata (con il punto della bozza quando
presente), documenti, fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e,
in modo euristico, l'assenza di punteggi, probabilità di finanziamento, giudizi di qualità, promesse di esito e
conclusioni sull'ammissibilità. NON valuta la domanda e NON verifica che le fonti o la bozza dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-application-reviewer"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "bozza")
ESSENZIALI = ("misura", "bozza")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI = {"sezione_richiesta", "allegato", "dichiarazione", "firma", "limite_formale", "contenuto_richiesto", "altro"}
# Riscontro per elemento (etichette di lavoro) e stati della riga ammessi con ciascuno.
RISCONTRI = {"presente": {"VERIFICATO", "DA_CONFERMARE"}, "assente": {"VERIFICATO", "DA_CONFERMARE"},
             "da_confermare": {"DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}, None: {"NON_APPLICABILE"}}
DOC_CATEGORIE = {"bozza_o_domanda", "allegato_della_domanda", "comunicazione_ente", "altro"}
BOZZA_CAT = "bozza_o_domanda"
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("riscontri", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
RIS_KEYS = {"id", "elemento", "tipo_elemento", "testo_letto", "fonte_id", "riferimento_fonte", "riscontro", "punto_bozza",
            "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("qualit", "forz", "debol", "miglioram", "correzion", "riscrit", "severit", "gravit", "rilievo")
EXTRA_MERIT = vc.QUALITY + vc.PROMISE + [
    r"\b(?:è|risulta|risultano|appare|appaiono|sono|sembra)\s+(?:del\s+tutto\s+|ancora\s+|molto\s+)?(?:in)?complet[oaie]\b",
    r"\b(?:andrebbe|andrebbero|sarebbe\s+meglio|sarebbe\s+opportun\w+|è\s+opportun\w+|si\s+potrebbe\s+migliorare)\b",
]


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, extra_key_parts=EXTRA_KEY_PARTS, extra_merit=EXTRA_MERIT)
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
    bozze_docs = {i: d for i, d in docs.items() if d.get("categoria") == BOZZA_CAT}
    bozza_read = any(d.get("fornito") is True and d.get("examined") is True for d in bozze_docs.values())

    rows_open = False
    for i, r in enumerate(doc["riscontri"], 1):
        lab = f"riscontro {i}"
        if not vc.keys_exact(r, RIS_KEYS, lab, errs):
            continue
        if r.get("tipo_elemento") not in TIPI:
            errs.append(f"{lab}: tipo_elemento '{r.get('tipo_elemento')}' non ammesso (ammessi: {', '.join(sorted(TIPI))})")
        for k in ("elemento", "testo_letto", "riferimento_fonte"):
            if vc.is_placeholder(r.get(k)):
                errs.append(f"{lab}: {k} reale richiesto (l'elemento si legge nel testo incollato dell'avviso: sintesi, parole "
                            "del testo, punto)")
        f = by_id.get(r.get("fonte_id"))
        if f is None:
            errs.append(f"{lab}: fonte_id '{r.get('fonte_id')}' non è l'id di una voce di fonti_da_consultare")
        elif f.get("examined") is not True:
            errs.append(f"{lab}: l'elemento si legge solo in un testo incollato ed esaminato: la fonte '{r.get('fonte_id')}' non "
                        "lo è")
        elif f.get("status") == "CONFLITTO_FONTI":
            errs.append(f"{lab}: la fonte '{r.get('fonte_id')}' è in CONFLITTO_FONTI: l'elemento non si legge finché non si sa "
                        "quale testo fa fede")
        ris, s = r.get("riscontro"), r.get("status")
        if ris not in RISCONTRI:
            errs.append(f"{lab}: riscontro '{ris}' non ammesso (ammessi: presente, assente, da_confermare; null solo con "
                        "NON_APPLICABILE)")
        elif s not in RISCONTRI[ris]:
            errs.append(f"{lab}: riscontro {ris} con stato {s}: ammessi {', '.join(sorted(RISCONTRI[ris]))}")
        vc.opt_text(r.get("punto_bozza"), f"{lab}: punto_bozza", errs)
        if ris == "presente" and r.get("punto_bozza") is None:
            errs.append(f"{lab}: riscontro presente: punto_bozza indica dove si trova nella bozza (sezione, quadro, pagina)")
        if ris in ("assente", None) and r.get("punto_bozza") is not None:
            errs.append(f"{lab}: riscontro {ris or 'null'}: punto_bozza null")
        vc.check_meta(r, lab, errs, set().union(*RISCONTRI.values()), True, value_needs_value=False)
        ids = vc.check_documenti_ids(r.get("documenti_ids"), docs, lab, errs)
        if ris in ("presente", "assente") and not any(x in bozze_docs and docs[x].get("fornito") is True for x in ids):
            errs.append(f"{lab}: riscontro {ris}: documenti_ids indica la bozza incollata (documento {BOZZA_CAT} fornito); una "
                        "bozza citata e non incollata non si riscontra")
        if ris in ("presente", "assente") and r.get("examined") is not True:
            errs.append(f"{lab}: riscontro {ris}: la bozza è esaminata (examined true, source_ref; data_fonte se datata)")
        if s not in ("VERIFICATO", "NON_APPLICABILE") or (f is not None and f.get("status") != "VERIFICATO"):
            rows_open = True
    vc.unique_ids(doc["riscontri"], "riscontri", errs)

    targets = dict(st)
    for coll in ("riscontri", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    if not blocked_data and st.get("bozza") in vc.KNOWN and not bozze_docs:
        errs.append(f"documenti: la bozza indicata dall'utente si elenca come documento {BOZZA_CAT} (fornito o citato)")
    if not blocked_fonti and not (avviso_read and bozza_read):
        missing = [x for x, ok in (("avviso", avviso_read), ("bozza", bozza_read)) if not ok]
        blocked_fonti = "testo non incollato né esaminato (" + ", ".join(missing) + "): i riscontri non si possono fare"
        if not blocked_data:
            wanted = set()
            if not avviso_read:
                wanted |= {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}
            if not bozza_read:
                wanted |= set(bozze_docs)
            if not any(isinstance(q, dict) and q.get("resolves") in wanted for q in doc["questions"]):
                errs.append("questions: senza avviso o bozza incollati serve una domanda che ne chieda il testo (resolves: id "
                            "della fonte avviso_o_bando o del documento bozza_o_domanda)")
    if not (avviso_read and bozza_read) and doc["riscontri"]:
        errs.append("riscontri: senza avviso e bozza entrambi incollati ed esaminati non si fa alcun riscontro (nessun "
                    "elemento a memoria, nessuna bozza immaginata)")
    if avviso_read and bozza_read and not doc["riscontri"]:
        errs.append("riscontri: avviso e bozza sono incollati ed esaminati: la scheda riporta almeno un riscontro")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if rows_open:
        blockers.append("riscontri da confermare, su bozza senza data o su elementi letti in una fonte non VERIFICATO")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=(), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_application_reviewer.py", validate))
