#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-project-designer (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_project_designer.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(intervento, soggetto) e la misura, la struttura del progetto (contesto, problemi, obiettivi generali e specifici,
attività, output, risultati, impatti, indicatori, rischi, con i nomi dei campi `project` di core/dossier.schema.json),
le voci SOLO come dichiarate dall'utente o lette in un testo incollato, le voci PROPOSTA della skill senza valori (nessun
numero, nessun dato dell'indicatore), gli indicatori con unità, baseline, target, periodo e metodo solo dichiarati o
letti, i collegamenti fra voci, documenti, fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito
determinato dalle regole e, in modo euristico, l'assenza di promesse di esito, punteggi, conclusioni sull'ammissibilità e
date calcolate. NON valuta il progetto e NON verifica che le fonti dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-project-designer"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("intervento", "soggetto", "misura")
ESSENZIALI = ("intervento", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
# Componenti della struttura, nell'ordine della SKILL, con il campo `project` di core/dossier.schema.json (mappato da
# core/export_eu_dossier.py) a cui corrispondono.
DOSSIER_MAP = {"contesto": "context", "problemi": "problems", "obiettivi_generali": "general_goals",
               "obiettivi_specifici": "specific_goals", "attivita": "activities", "output": "outputs",
               "risultati": "outcomes", "impatti": "impacts", "indicatori": "indicators", "rischi": "risks"}
COMPONENTI = tuple(DOSSIER_MAP)
# Campi dell'indicatore, con il campo dell'indicatore di `project.indicators` a cui corrispondono.
INDICATORE_MAP = {"unita": "unit", "baseline": "baseline", "target": "target", "periodo": "period",
                  "metodo_rilevazione": "measurement_method"}
DOC_CATEGORIE = {"studio_o_analisi", "piano_aziendale", "preventivo_o_contratto", "dati_aziendali",
                 "attestazione_di_terzi", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("voci", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
VOCE_KEYS = {"id", "componente", "testo", "collegata_a", "indicatore", "fonti_ids", "documenti_ids"} | vc.META
VOCE_STATUSES = vc.ITEM_STATUSES | {"PROPOSTA"}
DIGIT_RE = re.compile(r"\d")


def known_voci(doc):
    """Indici delle voci dichiarate o lette: solo lì testo e indicatore riportano valori (anche numeri e importi)."""
    voci = doc.get("voci") if isinstance(doc, dict) else None
    return {i for i, v in enumerate(voci or []) if isinstance(v, dict) and v.get("status") in vc.KNOWN}


def make_lenient(doc):
    known = known_voci(doc)

    def lenient(path):
        if vc.is_value_path(path):
            return True
        m = re.match(r"^/voci\[(\d+)\]/(testo|indicatore/\w+)$", path)
        return bool(m) and int(m.group(1)) in known
    return lenient


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, lenient=make_lenient(doc), merit=vc.MERIT_PROJECT, extra_merit=vc.PROMISE)
    if not vc.check_header(doc, TOP_KEYS, LISTS, errs):
        return errs
    allowed_rinvii = (vc.repo_skills(ROOT) if skills is None else set(skills)) - {SELF}
    for k in FATTI:
        allowed = vc.ITEM_STATUSES if k == "misura" else vc.FACT_STATUSES
        if not vc.check_fact(doc[k], k, errs, allowed):
            return errs
    st = {k: doc[k].get("status") for k in FATTI}
    by_id = vc.check_fonti_da_consultare(doc["fonti_da_consultare"], FONTI, errs)
    vc.check_documenti(doc["documenti"], DOC_CATEGORIE, errs)
    docs = vc.doc_index(doc["documenti"])
    voci = {v["id"]: v for v in doc["voci"] if isinstance(v, dict) and isinstance(v.get("id"), str)}

    voci_open, ind_open = False, False
    for i, v in enumerate(doc["voci"], 1):
        lab = f"voce {i}"
        if not vc.keys_exact(v, VOCE_KEYS, lab, errs):
            continue
        comp, s, testo = v.get("componente"), v.get("status"), v.get("testo")
        if comp not in COMPONENTI:
            errs.append(f"{lab}: componente '{comp}' non ammesso (ammessi: {', '.join(COMPONENTI)})")
        vc.opt_text(testo, f"{lab}: testo", errs)
        vc.check_meta(v, lab, errs, VOCE_STATUSES, testo is not None, value_needs_value=False)
        if s in vc.KNOWN and testo is None:
            errs.append(f"{lab}: {s} richiede il testo della voce (come dichiarato o letto)")
        if s == "PROPOSTA":
            if testo is None:
                errs.append(f"{lab}: PROPOSTA richiede il titolo neutro della voce proposta (senza valori)")
            elif DIGIT_RE.search(testo):
                errs.append(f"{lab}: voce PROPOSTA senza valori: nessun numero (target, importo, quantità, data) nel testo; "
                            "i valori li dichiara l'utente")
            if v.get("note") is None:
                errs.append(f"{lab}: PROPOSTA richiede una nota (voce proposta dalla skill, da confermare o compilare "
                            "dall'utente)")
            if v.get("examined") is True or v.get("documenti_ids") or v.get("fonti_ids"):
                errs.append(f"{lab}: PROPOSTA è una voce della skill: examined false, nessuna fonte o documento collegato")
        if s not in vc.KNOWN and s != "PROPOSTA" and testo is not None:
            errs.append(f"{lab}: {s} richiede testo null (la voce non si scrive per inferenza)")
        vc.check_fonti_ids(v.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(v.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(v, by_id, docs, lab, errs)
        links = vc.check_ids(v.get("collegata_a"), voci, lab, errs, "collegata_a")
        if v.get("id") in links:
            errs.append(f"{lab}: collegata_a non contiene la voce stessa")
        ind = v.get("indicatore")
        if comp != "indicatori":
            if ind is not None:
                errs.append(f"{lab}: indicatore solo per il componente 'indicatori' (altrimenti null)")
        elif vc.keys_exact(ind, set(INDICATORE_MAP), f"{lab}, indicatore", errs):
            for k, x in ind.items():
                vc.opt_text(x, f"{lab}, indicatore, {k}", errs)
            if s not in vc.KNOWN and any(x is not None for x in ind.values()):
                errs.append(f"{lab}: indicatore {s}: unità, baseline, target, periodo e metodo restano null (nessun valore "
                            "inventato o proposto dalla skill: li dichiara l'utente o si leggono in un testo incollato)")
            if s in vc.KNOWN and any(x is None for x in ind.values()):
                ind_open = True
        if s not in vc.KNOWN and s != "NON_APPLICABILE":
            voci_open = True
    vc.unique_ids(doc["voci"], "voci", errs)

    targets = dict(st)
    for coll in ("voci", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    known_st = {k: ("DICHIARATO" if v == "NON_APPLICABILE" else v) for k, v in st.items()}
    vc.common_blockers(doc, known_st, FONTI, blockers)
    if voci_open:
        blockers.append("voci proposte dalla skill, mancanti, da confermare o in conflitto")
    if ind_open:
        blockers.append("indicatori senza unità, baseline, target, periodo o metodo dichiarati o letti")
    present = {v.get("componente") for v in doc["voci"] if isinstance(v, dict)}
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
        missing = [c for c in COMPONENTI if c not in present]
        if missing:
            errs.append("voci: la scheda operativa presenta la struttura intera, almeno una voce per componente (dichiarata, "
                        "letta, PROPOSTA senza valori, MANCANTE o NON_APPLICABILE); mancano: " + ", ".join(missing))
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("voci",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_project_designer.py", validate))
