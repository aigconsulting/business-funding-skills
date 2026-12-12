#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-post-submission-tracker (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_post_submission_tracker.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto), il registro degli eventi dopo l'invio (presentazione, ricevuta o protocollo, richieste di
integrazione, risposte dell'impresa, comunicazioni dell'ente, graduatorie, provvedimenti) con la data SOLO come letta in
un testo fornito ed esaminato o dichiarata dall'utente, in ordine di data, i termini indicati dall'ente COME SCRITTI (mai
convertiti in una data), documenti, fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato
dalle regole e, in modo euristico, l'assenza di previsioni di tempi o di esito, di silenzio-assenso presunto, di risposte
all'ente date per inviate e di conclusioni sul finanziamento. NON verifica che il registro sia completo e NON verifica
che le fonti dicano quanto riportato.
"""
import datetime, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-post-submission-tracker"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto")
ESSENZIALI = ("misura", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
TIPI = {"presentazione", "ricevuta_o_protocollo", "richiesta_integrazioni", "risposta_dell_impresa", "comunicazione_ente",
        "graduatoria", "provvedimento", "altro"}
EVENT_STATUSES = vc.FACT_STATUSES - {"MANCANTE"}  # un evento si registra perché dichiarato o letto: la skill non ne apre
DOC_CATEGORIE = {"ricevuta_o_protocollo", "comunicazione_ente", "graduatoria_o_provvedimento", "risposta_dell_impresa",
                 "altro"}
FONTI = {"avviso_o_bando", "pagina_ufficiale_misura"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("eventi", "termini", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
EV_KEYS = {"id", "tipo_evento", "descrizione", "data", "testo_letto", "riferimento_fonte", "fonti_ids",
           "documenti_ids"} | vc.META
TERM_KEYS = {"id", "evento_id", "descrizione", "value", "testo_letto", "riferimento_fonte", "fonti_ids",
             "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("bozza", "testo_risposta", "risposta_propost", "tempi_", "attesa", "silenzio", "data_prevista",
                   "esito_previst")
EXTRA_MERIT = vc.TIME_FORECAST + vc.ACTION_CLAIM + vc.PROMISE + [
    # graduatoria, concessione, erogazione non sono equivalenti: la skill non conclude sul finanziamento
    r"\b(?:siete|sei|siamo|è|sono|risulta|risultano)\s+(?:stat[aoie]\s+)?(?:finanziat\w+|concess\w+|aggiudicat\w+|"
    r"vincitor\w+|vincitric\w+)\b",
]
MESI = {m: i for i, m in enumerate(vc.MESI, 1)}
WRITTEN_DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b|\b(\d{1,2})/(\d{1,2})/(\d{4})\b|\b(\d{1,2})\s+(" + "|".join(vc.MESI)
                             + r")\s+(\d{4})\b", re.I)


def lenient(path):
    """Valori dei fatti e dei termini, data dell'evento come scritta o dichiarata."""
    return vc.is_value_path(path) or path.endswith("/data")


def written_date(text):
    """Prima data leggibile nel testo (AAAA-MM-GG, GG/MM/AAAA, «5 marzo 2027»), oppure None: serve solo a controllare
    l'ordine del registro, non a calcolare nulla."""
    m = WRITTEN_DATE_RE.search(text or "")
    if not m:
        return None
    try:
        if m.group(1):
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if m.group(4):
            return datetime.date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
        return datetime.date(int(m.group(9)), MESI[m.group(8).lower()], int(m.group(7)))
    except ValueError:
        return None


def check_item(it, lab, errs, by_id, docs, allowed, value_field):
    vc.opt_text(it.get("descrizione"), f"{lab}: descrizione", errs)
    if it.get("descrizione") is None:
        errs.append(f"{lab}: descrizione reale richiesta (sintesi neutra)")
    vc.opt_text(it.get(value_field), f"{lab}: {value_field}", errs)
    vc.opt_text(it.get("testo_letto"), f"{lab}: testo_letto", errs)
    vc.opt_text(it.get("riferimento_fonte"), f"{lab}: riferimento_fonte", errs)
    vc.check_meta(it, lab, errs, allowed, it.get(value_field) is not None, value_needs_value=(value_field == "value"))
    vc.check_fonti_ids(it.get("fonti_ids"), by_id, lab, errs, required=False)
    vc.check_documenti_ids(it.get("documenti_ids"), docs, lab, errs)
    vc.check_examined_basis(it, by_id, docs, lab, errs)
    vc.check_read_point(it, lab, errs)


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
    eventi = {e["id"]: e for e in doc["eventi"] if isinstance(e, dict) and isinstance(e.get("id"), str)}

    open_items, targets, last = False, dict(st), None
    for i, e in enumerate(doc["eventi"], 1):
        lab = f"evento {i}"
        if not vc.keys_exact(e, EV_KEYS, lab, errs):
            continue
        if e.get("tipo_evento") not in TIPI:
            errs.append(f"{lab}: tipo_evento '{e.get('tipo_evento')}' non ammesso (ammessi: {', '.join(sorted(TIPI))})")
        check_item(e, lab, errs, by_id, docs, EVENT_STATUSES, "data")
        vc.check_as_written(e, "data", lab, errs, sources=("testo_letto", "source_ref"))
        s = e.get("status")
        if s in vc.KNOWN and e.get("data") is None:
            open_items = True  # evento senza data letta o dichiarata: si chiede (resolves `<id>.data`), non si stima
            if isinstance(e.get("id"), str):
                targets[f"{e['id']}.data"] = "MANCANTE"
        if s == "VERIFICATO" and e.get("data") is None:
            errs.append(f"{lab}: VERIFICATO richiede la data come si legge nel testo esaminato")
        if s in ("CONFLITTO_FONTI", "DA_CONFERMARE", "NON_VERIFICABILE") and e.get("data") is not None:
            errs.append(f"{lab}: {s} con data: la data resta null finché non è letta o dichiarata senza conflitto")
        if s not in vc.KNOWN:
            open_items = True
        d = written_date(e.get("data"))
        if d is not None:
            if last is not None and d < last:
                errs.append(f"{lab}: il registro segue l'ordine delle date come scritte o dichiarate (questa data precede "
                            "quella dell'evento precedente)")
            last = d
        if isinstance(e.get("id"), str):
            targets.setdefault(e["id"], s)
    vc.unique_ids(doc["eventi"], "eventi", errs)

    for i, t in enumerate(doc["termini"], 1):
        lab = f"termine {i}"
        if not vc.keys_exact(t, TERM_KEYS, lab, errs):
            continue
        if t.get("evento_id") not in eventi:
            errs.append(f"{lab}: evento_id '{t.get('evento_id')}' non è l'id di un evento del registro (il termine nasce da "
                        "una comunicazione registrata)")
        check_item(t, lab, errs, by_id, docs, vc.FACT_STATUSES, "value")
        vc.check_as_written(t, "value", lab, errs)
        if t.get("status") not in vc.KNOWN:
            open_items = True
        if isinstance(t.get("id"), str):
            targets.setdefault(t["id"], t.get("status"))
    vc.unique_ids(doc["termini"], "termini", errs)

    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc, sections=("eventi",))
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if open_items:
        blockers.append("eventi o termini senza data, non dichiarati né letti, da confermare o in conflitto")
    if not doc["eventi"]:
        blockers.append("nessun evento dichiarato o letto")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("eventi", "termini"), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_post_submission_tracker.py", validate))
