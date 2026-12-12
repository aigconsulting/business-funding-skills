#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-funding-eligibility-checker (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_eligibility_checker.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto, progetto), la matrice requisito | prova | documento/sezione | stato con i requisiti letti SOLO in un
testo incollato ed esaminato (avviso, allegati, atti richiamati), le prove dell'utente con il loro stato, documenti,
fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico,
l'assenza di conclusioni sull'ammissibilità, sul possesso dei requisiti, sulla dimensione d'impresa, sui massimali e
sul regime di aiuto. NON verifica i requisiti e NON verifica che le fonti dicano quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-funding-eligibility-checker"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto", "progetto")
ESSENZIALI = ("misura", "soggetto", "progetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
AMBITI = {"beneficiario", "progetto", "spese", "domanda_e_termini", "regime_e_cumulo", "esclusioni", "altro"}
DOC_CATEGORIE = {"visura_o_atto_costitutivo", "bilancio_o_dichiarazione_fiscale", "preventivo_o_contratto",
                 "dichiarazione_aiuti_ricevuti", "attestazione_di_terzi", "comunicazione_ente", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche", "normativa_richiamata"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills",)
LISTS = ("requisiti", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
REQ_KEYS = {"id", "ambito", "requisito", "testo_letto", "fonte_id", "riferimento_fonte", "prova", "documenti_ids"} | vc.META


def lenient(path):
    """La prova riporta i valori dichiarati o letti nei documenti dell'utente (anche importi e numeri)."""
    return vc.is_value_path(path) or path.endswith("/prova")


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, lenient=lenient)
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

    rows_open = False
    for i, r in enumerate(doc["requisiti"], 1):
        lab = f"requisito {i}"
        if not vc.keys_exact(r, REQ_KEYS, lab, errs):
            continue
        if r.get("ambito") not in AMBITI:
            errs.append(f"{lab}: ambito '{r.get('ambito')}' non ammesso (ammessi: {', '.join(sorted(AMBITI))})")
        for k in ("requisito", "testo_letto", "riferimento_fonte"):
            if vc.is_placeholder(r.get(k)):
                errs.append(f"{lab}: {k} reale richiesto (il requisito si legge nel testo incollato: sintesi, parole del testo, "
                            "punto o sezione)")
        f = by_id.get(r.get("fonte_id"))
        if f is None:
            errs.append(f"{lab}: fonte_id '{r.get('fonte_id')}' non è l'id di una voce di fonti_da_consultare")
        elif f.get("examined") is not True:
            errs.append(f"{lab}: il requisito si legge solo in un testo incollato ed esaminato: la fonte '{r.get('fonte_id')}' "
                        "non lo è (un avviso citato, scaricato o consultato e non incollato non dà requisiti)")
        elif f.get("status") == "CONFLITTO_FONTI":
            errs.append(f"{lab}: la fonte '{r.get('fonte_id')}' è in CONFLITTO_FONTI: il requisito non si legge finché non si sa "
                        "quale testo fa fede")
        vc.opt_text(r.get("prova"), f"{lab}: prova", errs)
        vc.check_meta(r, lab, errs, vc.ITEM_STATUSES, r.get("prova") is not None)
        ids = vc.check_documenti_ids(r.get("documenti_ids"), docs, lab, errs)
        if r.get("examined") is True and not any(docs.get(x, {}).get("fornito") is True for x in ids):
            errs.append(f"{lab}: prova esaminata: documenti_ids indica almeno un documento fornito (un documento citato e non "
                        "fornito non si esamina)")
        if r.get("status") not in vc.KNOWN + ("NON_APPLICABILE",) or (f is not None and f.get("status") != "VERIFICATO"):
            rows_open = True
    vc.unique_ids(doc["requisiti"], "requisiti", errs)
    if not avviso_read and doc["requisiti"]:
        errs.append("requisiti: senza un avviso_o_bando incollato ed esaminato la matrice resta vuota (i requisiti non si "
                    "scrivono a memoria né da allegati staccati dall'avviso)")
    if avviso_read and not doc["requisiti"]:
        errs.append("requisiti: l'avviso è incollato ed esaminato: la matrice riporta almeno un requisito letto")

    targets = dict(st)
    for coll in ("requisiti", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    if not blocked_fonti and not avviso_read:
        blocked_fonti = "testo dell'avviso non incollato né esaminato: i requisiti non si possono leggere"
        if not blocked_data:
            avvisi = {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}
            if not any(isinstance(q, dict) and q.get("resolves") in avvisi for q in doc["questions"]):
                errs.append("questions: senza avviso incollato serve una domanda che ne chieda il testo (resolves: id della "
                            "fonte avviso_o_bando)")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if rows_open:
        blockers.append("requisiti con prova mancante, da confermare o in conflitto, o letti in una fonte non VERIFICATO")
    if not blocked_data and not blocked_fonti:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=bool(blocked_data or blocked_fonti), registers=(), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_eligibility_checker.py", validate))
