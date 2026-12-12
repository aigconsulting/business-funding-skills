#!/usr/bin/env python3
"""Validatore della scheda di lavoro di business-internationalization (solo libreria standard).

Uso (dalla radice del repo): python3 scripts/validate_internationalization.py scheda.json

Controlla struttura, stati del vocabolario skills-core 0.4.0, coerenza fra stato ed evidenza, i dati essenziali
(misura, soggetto, mercati), i mercati obiettivo dell'impresa SOLO dichiarati dall'utente o letti nei suoi documenti
(mai nell'avviso, mai a memoria), le condizioni della misura per l'internazionalizzazione (spese, paesi ammessi,
importi, quota a fondo perduto, tasso, durata, garanzie, regime, cumulo, obblighi, rendicontazione, erogazione, revoca)
LETTE nel testo incollato ed esaminato dell'avviso con parole e punto, o dichiarate dall'utente (aperte), con il valore
COME SCRITTO; l'aritmetica sui soli valori dichiarati o letti, ricalcolata, dichiarata come tale e senza tassi;
documenti, fonti da consultare per categoria, domande, rinvii e rifiuti, l'esito determinato dalle regole e, in modo
euristico, l'assenza di dati o giudizi sui mercati, di contributi o prestiti dati per acquisiti o approvati, di calcoli
sul prestito, di giudizi di ammissibilità o convenienza e di promesse di esito. NON verifica che la scheda comprenda
tutte le condizioni dell'avviso né che il testo dica quanto riportato.
"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validator_common as vc

SELF = "business-internationalization"
ROOT = pathlib.Path(__file__).resolve().parents[1]
FATTI = ("misura", "soggetto")
ESSENZIALI = ("misura", "soggetto", "mercati")  # in ordine di priorità delle domande (SKILL, «Domande»)
MODALITA = {"export_diretto", "distributore_o_agente", "filiale_o_sede_estera", "e_commerce", "fiere_ed_eventi",
            "partnership_o_joint_venture", "altro"}
VOCI = {"spese_ammissibili", "paesi_ammessi_o_esclusi", "intensita_o_percentuale", "importo_minimo", "importo_massimo",
        "quota_a_fondo_perduto", "tasso_agevolato", "durata", "preammortamento", "garanzie_richieste", "regime_di_aiuto",
        "cumulo", "obblighi_e_vincoli", "rendicontazione", "erogazione", "revoca_e_decadenza", "gestore_o_ente", "altro"}
TASSI = ("tasso_agevolato",)
UNITA_PER_VOCE = {"tasso_agevolato": {"percentuale", "altro"}, "intensita_o_percentuale": {"percentuale", "altro"},
                  "importo_minimo": {"euro", "altro"}, "importo_massimo": {"euro", "altro"},
                  "durata": {"mesi", "anni", "altro"}, "preammortamento": {"mesi", "anni", "altro"}}
DOC_CATEGORIE = {"piano_di_internazionalizzazione", "preventivo_o_piano_spese", "contratto_o_accordo_commerciale",
                 "comunicazione_ente_o_gestore", "documento_interno", "altro"}
FONTI = {"avviso_o_bando", "allegati_e_rettifiche"}
PRIMARY = "avviso_o_bando"
EXTERNAL = ("eu-funding-skills", "internationalization-skills")
LISTS = ("mercati", "condizioni", "aritmetica", "documenti", "fonti_da_consultare", "questions", "rinvii", "not_covered",
         "refused")
TOP_KEYS = {"scheda_version", "request_summary", "outcome", "outcome_reason"} | set(FATTI) | set(LISTS)
MKT_KEYS = {"id", "paese_o_area", "modalita_di_ingresso", "descrizione", "documenti_ids"} | vc.META
EXTRA_KEY_PARTS = ("potenzial", "dimensione_mercato", "crescita_mercato", "attrattiv", "acquisit", "spettant",
                   "piano_di_ammortamento", "importo_rata", "approvat")
_APPROVED = r"(?:approvat\w+|concess\w+|deliberat\w+|accordat\w+|ottenut\w+|garantit\w+|assicurat\w+)\b"
EXTRA_MERIT = vc.MARKET_DATA + vc.GRANT_ACQUIRED + vc.LOAN_CALC + vc.PROMISE + vc.TIME_FORECAST + [
    # il massimo dell'avviso non è un finanziamento approvato: solo le frasi sul CASO dell'impresa (soggetto «vostro»,
    # pronome «vi è stato», tempo «è già», «è stato», «sarà», «risulta»); la descrizione neutra dell'avviso («quota del
    # finanziamento concessa a fondo perduto», «il finanziamento è concesso a tasso agevolato») non lo è (Tema 5 della
    # prima prova cieca)
    r"\b(?:vostr[oa]|nostr[oa]|tu[oa]|lor[oa])\s+(?:prestito|finanziamento|mutuo)\b[^.;]{0,40}?\b" + _APPROVED,
    r"\b(?:vi|ti|ci|le|gli)\s+(?:è|sarà|viene|verrà)\s+(?:stat[oa]\s+|già\s+|ormai\s+)*" + _APPROVED,
    r"\b(?:prestito|finanziamento|mutuo)\s+(?:è\s+stat[oa]|è\s+già|è\s+ormai|risulta|sarà|verrà|ormai|già)\s+"
    r"(?:già\s+|stat[oa]\s+|sicuramente\s+|certamente\s+)*" + _APPROVED,
    r"\b(?:avete|abbiamo|hai|ha)\s+(?:già\s+)?(?:ottenuto|avuto)\s+(?:il\s+|un\s+)?(?:prestito|finanziamento|mutuo)\b",
    # «approvato», «deliberato», «accordato», «ottenuto» parlano sempre di una pratica; «concesso», «garantito», «assicurato»
    # anche dell'avviso o dello strumento («prestito garantito»): da soli non bastano
    r"\b(?:prestito|finanziamento|mutuo)\s+(?:approvat\w+|deliberat\w+|accordat\w+|ottenut\w+)\b",
    # nessun mercato giudicato o raccomandato dalla skill
    r"\b(?:mercat[oi]|paes[ei])\s+(?:(?:più|meno)\s+(?:adatt\w+|indicat\w+)|adatt\w+|promettent\w+|consigliat\w+|"
    r"ideal\w+|miglior\w*|giust\w+)\b",
]


def lenient(path):
    """Valori dei fatti e valore della condizione come scritto (importi, percentuali, durate come letti o detti)."""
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

    targets = dict(st)
    if doc["mercati"] == []:
        targets["mercati"] = "MANCANTE"  # nessun mercato dichiarato: dato essenziale aperto
    open_items = False
    for i, m in enumerate(doc["mercati"], 1):
        lab = f"mercato {i}"
        if not vc.keys_exact(m, MKT_KEYS, lab, errs):
            continue
        vc.opt_text(m.get("paese_o_area"), f"{lab}: paese_o_area", errs)
        if vc.is_placeholder(m.get("descrizione")):
            errs.append(f"{lab}: descrizione reale richiesta (il mercato con le parole dell'utente o del suo documento, "
                        "senza dati di mercato)")
        if m.get("modalita_di_ingresso") is not None and m.get("modalita_di_ingresso") not in MODALITA:
            errs.append(f"{lab}: modalita_di_ingresso '{m.get('modalita_di_ingresso')}' non ammessa (ammesse: "
                        f"{', '.join(sorted(MODALITA))} oppure null)")
        vc.check_meta(m, lab, errs, vc.FACT_STATUSES - {"MANCANTE"}, m.get("paese_o_area") is not None)
        ids = vc.check_documenti_ids(m.get("documenti_ids"), docs, lab, errs)
        if m.get("examined") is True and not any(docs.get(x, {}).get("fornito") is True for x in ids):
            errs.append(f"{lab}: mercato esaminato: documenti_ids indica il documento dell'utente fornito (i mercati "
                        "dell'impresa non si leggono nell'avviso né a memoria)")
        if m.get("status") not in vc.KNOWN:
            open_items = True
        if isinstance(m.get("id"), str):
            targets.setdefault(m["id"], m.get("status"))
    vc.unique_ids(doc["mercati"], "mercati", errs)

    cond_open, item_targets, valori = vc.check_voci(doc["condizioni"], VOCI, by_id, docs, errs, numbers=True)
    open_items = open_items or cond_open
    for i, c in enumerate(doc["condizioni"], 1):
        if isinstance(c, dict) and c.get("voce") in UNITA_PER_VOCE and c.get("unita") is not None \
                and c.get("unita") not in UNITA_PER_VOCE[c["voce"]]:
            errs.append(f"condizione {i}: voce {c['voce']} con unita '{c.get('unita')}': ammesse "
                        f"{', '.join(sorted(UNITA_PER_VOCE[c['voce']]))} (importi, percentuali, tassi e durate sono voci distinte)")
    vc.check_aritmetica_dichiarata(doc["aritmetica"], valori, errs, excluded_voci=TASSI)
    for k, v in item_targets.items():
        targets.setdefault(k, v)
    for coll in ("documenti", "fonti_da_consultare"):
        for it in doc[coll]:
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                targets.setdefault(it["id"], it.get("status"))
    vc.check_questions(doc["questions"], targets, list(ESSENZIALI), errs, doc=doc)
    vc.check_aux(doc, allowed_rinvii, SELF, errs, external=EXTERNAL)

    ess = {"misura": st["misura"], "soggetto": st["soggetto"], "mercati": targets.get("mercati", "DICHIARATO")}
    blocked_data, blocked_fonti = vc.blocked_by(ess, ESSENZIALI)
    if not blocked_fonti and not avviso_read:
        blocked_fonti = "testo dell'avviso non incollato né esaminato: le condizioni della misura non si possono leggere"
        if not blocked_data:
            vc.text_request_question(doc, {i for i, f in by_id.items() if f.get("categoria") == PRIMARY}, errs, "avviso")
    if avviso_read and not doc["condizioni"]:
        errs.append("condizioni: l'avviso è incollato ed esaminato: la scheda riporta almeno una condizione letta")
    blockers = []
    vc.common_blockers(doc, st, FONTI, blockers, primary=PRIMARY)
    if open_items:
        blockers.append("mercati o condizioni dichiarati e non letti, da confermare o in conflitto")
    blocked = bool(blocked_data or blocked_fonti)
    if not blocked:
        vc.require_all_categories(vc.sources_by_category(doc["fonti_da_consultare"]), FONTI, errs)
    vc.check_blocked_sheet(doc, errs, blocked=blocked, registers=("mercati", "condizioni"), categories=FONTI)
    if blocked and doc["aritmetica"]:
        errs.append("aritmetica: nessuna operazione in una scheda bloccata")
    vc.decide_outcome(doc["outcome"], errs, blocked_data=blocked_data, blocked_fonti=blocked_fonti, blockers=blockers, doc=doc)
    return errs


if __name__ == "__main__":
    sys.exit(vc.run_cli(sys.argv, "validate_internationalization.py", validate))
