#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-application-drafter (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_application_drafter.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, sezioni da redigere, soggetto), i fatti su cui si costruisce la bozza SOLO come dichiarati dall'utente o letti
in un testo incollato, le bozze per sezione con la marcatura fissa di bozza da rivedere, ogni frase collegata ad almeno
un fatto noto, i numeri di ogni frase presenti nei fatti collegati, gli impegni solo se dichiarati, documenti, fonti da
consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo euristico, l'assenza di
promesse di esito, punteggi, conclusioni sull'ammissibilità, date calcolate e invii. NON valuta il testo e NON verifica
che i fatti siano veri né che le fonti dicano quanto riportato.
"""
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-application-drafter"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "sezioni", "soggetto")
ESSENZIALI = ("misura", "sezioni", "soggetto")  # in ordine di priorità delle domande (SKILL, «Domande»)
MARCATURA = "BOZZA DA RIVEDERE: testo di lavoro, non approvato e non presentato"
DOC_CATEGORIE = {"scheda_di_progetto", "studio_o_analisi", "preventivo_o_contratto", "dati_aziendali",
                 "attestazione_di_terzi", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
EXTERNAL = ("eu-funding-skills",)
LISTS = ("fatti", "bozze", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered", "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
FATTO_KEYS = {"id", "contenuto", "fonti_ids", "documenti_ids"} | vc.META
BOZZA_KEYS = {"id", "sezione", "riferimento_fonte", "versione", "marcatura", "frasi", "fonti_ids", "documenti_ids"} | vc.META
FRASE_KEYS = {"id", "testo", "fatti_ids"}
BOZZA_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE"}
LINKABLE_FACTS = ("misura", "soggetto")  # fatti di primo livello a cui una frase può rinviare (per nome)
COMMITMENT_RE = re.compile(r"\bimpegn\w*|\bsi\s+obblig\w+|\bassum\w+\s+(?:l'|gli\s+)?obblig\w+|\bgarantir\w*\b|\bassicur\w+", re.I)
SENT_RE = [r"\b(?:ho|abbiamo|è\s+stat[ao]|sono\s+stat[ie]|viene|verrà)\s+(?:già\s+)?(?:inviat\w+|trasmess\w+|presentat\w+|"
           r"caricat\w+|protocollat\w+)\b"]


def lenient(path):
    """Il contenuto dei fatti e le frasi della bozza riportano i dati come dichiarati o letti (anche numeri e importi)."""
    return (vc.is_value_path(path) or re.fullmatch(r"/fatti\[\d+\]/contenuto", path) is not None
            or re.fullmatch(r"/bozze\[\d+\]/frasi\[\d+\]/testo", path) is not None)


def validate(doc, skills=None):
    """Restituisce l'elenco degli errori (vuoto = scheda valida)."""
    errs = vc.check_forbidden(doc, lenient=lenient, merit=vc.MERIT_PROJECT, extra_merit=vc.PROMISE + SENT_RE)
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

    fatti, fatti_open = {}, False
    for i, f in enumerate(doc["fatti"], 1):
        lab = f"fatto {i}"
        if not vc.keys_exact(f, FATTO_KEYS, lab, errs):
            continue
        vc.opt_text(f.get("contenuto"), f"{lab}: contenuto", errs)
        vc.check_meta(f, lab, errs, vc.FACT_STATUSES, f.get("contenuto") is not None)
        vc.check_fonti_ids(f.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(f.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(f, by_id, docs, lab, errs)
        if f.get("status") not in vc.KNOWN:
            fatti_open = True
        if isinstance(f.get("id"), str):
            if f["id"] in FATTI:
                errs.append(f"{lab}: id '{f['id']}' riservato ai fatti di primo livello")
            fatti[f["id"]] = f
    vc.unique_ids(doc["fatti"], "fatti", errs)
    linkable = dict(fatti)
    for k in LINKABLE_FACTS:
        linkable[k] = {"status": doc[k].get("status"), "contenuto": doc[k].get("value")}

    bozze_open = False
    for i, b in enumerate(doc["bozze"], 1):
        lab = f"bozza {i}"
        if not vc.keys_exact(b, BOZZA_KEYS, lab, errs):
            continue
        if vc.is_placeholder(b.get("sezione")):
            errs.append(f"{lab}: sezione reale richiesta (titolo della sezione come letto nel formulario o indicato dall'utente)")
        if vc.is_placeholder(b.get("versione")):
            errs.append(f"{lab}: versione reale richiesta (per esempio «1»)")
        if b.get("marcatura") != MARCATURA:
            errs.append(f"{lab}: marcatura obbligatoria e fissa: «{MARCATURA}»")
        vc.opt_text(b.get("riferimento_fonte"), f"{lab}: riferimento_fonte", errs)
        vc.check_meta(b, lab, errs, BOZZA_STATUSES, True, value_needs_value=False)
        vc.check_fonti_ids(b.get("fonti_ids"), by_id, lab, errs, required=False)
        vc.check_documenti_ids(b.get("documenti_ids"), docs, lab, errs)
        vc.check_examined_basis(b, by_id, docs, lab, errs)
        if b.get("status") == "VERIFICATO" and vc.is_placeholder(b.get("riferimento_fonte")):
            errs.append(f"{lab}: sezione VERIFICATO richiede riferimento_fonte (punto del formulario o dell'avviso)")
        if b.get("examined") is not True and b.get("riferimento_fonte") is not None:
            errs.append(f"{lab}: riferimento_fonte solo per una sezione letta in un testo incollato ed esaminato")
        if b.get("status") not in vc.KNOWN:
            bozze_open = True
        frasi = b.get("frasi")
        if not isinstance(frasi, list) or not frasi:
            errs.append(f"{lab}: frasi: almeno una frase (una bozza senza fatti dichiarati o letti non si scrive)")
            continue
        seen = set()
        for j, fr in enumerate(frasi, 1):
            fl = f"{lab}, frase {j}"
            if not vc.keys_exact(fr, FRASE_KEYS, fl, errs):
                continue
            if vc.is_placeholder(fr.get("id")) or fr.get("id") in seen:
                errs.append(f"{fl}: id reale e univoco nella bozza richiesto")
            seen.add(fr.get("id"))
            testo = fr.get("testo")
            if vc.is_placeholder(testo):
                errs.append(f"{fl}: testo reale richiesto")
                continue
            ids = vc.check_ids(fr.get("fatti_ids"), linkable, fl, errs, "fatti_ids", required=True)
            for x in ids:
                if linkable[x].get("status") not in vc.KNOWN:
                    errs.append(f"{fl}: il fatto '{x}' è {linkable[x].get('status')}: una frase si regge solo su fatti "
                                "DICHIARATO o VERIFICATO (il dato aperto resta in fatti, non entra nel testo)")
            sources = [linkable[x].get("contenuto") for x in ids]
            extra = vc.unbacked_numbers(testo, sources)
            if extra:
                errs.append(f"{fl}: numeri non presenti nei fatti collegati ({', '.join(extra)}): nessun dato, cifra o data "
                            "inventati nella bozza")
            if COMMITMENT_RE.search(testo) and not any(isinstance(s, str) and COMMITMENT_RE.search(s) for s in sources):
                errs.append(f"{fl}: impegno, obbligo o garanzia nel testo senza un fatto collegato che lo dichiari: nessun "
                            "impegno inventato")
    vc.unique_ids(doc["bozze"], "bozze", errs)

    targets = dict(st)
    for coll in ("fatti", "bozze", "documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc, sections=("fatti",))
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    blocked_data, blocked_fonti = vc.blocked_by(st, ESSENZIALI)
    if not blocked_data and not blocked_fonti and not any(f.get("status") in vc.KNOWN for f in fatti.values()):
        blocked_data = "nessun fatto dichiarato o letto su cui costruire la bozza"
    blocked = bool(blocked_data or blocked_fonti)
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers)
    if fatti_open:
        blockers.append("fatti richiesti dalla sezione mancanti, da confermare o in conflitto")
    if bozze_open:
        blockers.append("sezioni da confermare")
    if blocked:
        if doc["bozze"]:
            errs.append("bozze: nella scheda bloccata non si scrive alcuna bozza (mancano dati essenziali o fatti su cui "
                        "costruirla)")
    else:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
        if not doc["bozze"]:
            errs.append("bozze: la scheda operativa contiene almeno una bozza per una sezione richiesta")
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("fatti",), categories=FONTI)
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_application_drafter.py", validate))
