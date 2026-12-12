"""Correzioni dopo la prima prova cieca (2026-12-12): per ogni tema un caso ammesso e uno rifiutato, sulle funzioni comuni
e, dove la regola tocca le SKILL, su tutte le 20 skill a partire dal loro esempio."""
import copy, re, unittest

from test_validator_common import ROOT, SKILLS, load, vc


def refusal(text, field="reason"):
    return vc.check_forbidden({"refused": [{"request": "richiesta dell'utente", field: text}]})


def rifiuti_items(skill):
    """Temi elencati nella sezione Rifiuti della SKILL (senza le domande dell'utente citate tra «…», che vanno in `request`)."""
    txt = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
    sec = re.search(r"## Rifiuti\n(.*?)\n## ", txt, re.S).group(1).split(":", 1)[1]
    for item in sec.split(";"):
        item = re.sub(r"\s+", " ", re.sub(r"«[^»]*»", " ", item)).strip(" .,\n")
        item = re.sub(r"^(?:o|e)\s+", "", item).strip(" ,")
        if len(item) >= 4:
            yield item


class Tema1NomeDelTemaRifiutato(unittest.TestCase):
    """Nei motivi di `refused`/`not_covered` il NOME del tema è ammesso, anche in elenco; valori e promesse no."""

    def test_topic_names_admitted_also_in_lists(self):
        for ok in ("garanzia di esito", "punteggio previsto: tema escluso dalla skill", "giudizi di convenienza né raccomandazioni",
                   "scelta fra programmi e raccomandazione: fuori dal perimetro della skill",
                   "previsione dell'esito dell'istruttoria della banca e garanzia di esito",
                   "garanzia di esito e conclusione sull'ammissibilità", "punteggi, probabilità o garanzie di esito",
                   "calcolo di date interne a ritroso"):
            self.assertEqual(refusal(ok), [], ok)
            self.assertEqual(vc.check_forbidden({"not_covered": [{"topic": ok, "reason": ok}]}), [], ok)

    def test_values_and_promises_rejected(self):
        for bad in ("alta probabilità di successo", "punteggio 80", "punteggio previsto di 80", "punteggio alto",
                    "probabilità del 70%", "vi garantiamo l'esito", "vi diamo la garanzia di esito", "sicuramente finanziato",
                    "conviene il prestito", "ti consiglio il prestito"):
            self.assertTrue(refusal(bad), bad)

    def test_rifiuti_sections_of_all_skills_pass(self):
        for skill in SKILLS:
            m, ex = load(skill)
            for item in rifiuti_items(skill):
                s = copy.deepcopy(ex)
                s["refused"] = [{"request": "richiesta dell'utente", "reason": item}]
                self.assertEqual([e for e in m.validate(s) if "/refused" in e], [], f"{skill}: {item}")


class Tema2NomeDelTemaInOutcomeReason(unittest.TestCase):
    """Stessa regola del Tema 1 in `outcome_reason`, con gli stessi limiti; le altre formule restano rifiutate."""

    def reason(self, skill, text):
        m, ex = load(skill)
        s = copy.deepcopy(ex)
        s["outcome"], s["outcome_reason"] = "PARZIALE", text
        return [e for e in m.validate(s) if "/outcome_reason" in e]

    def test_topic_names_admitted(self):
        for skill, ok in (
                ("business-funding-classifier", "qualificazione del regime, giudizio di convenienza e garanzia rifiutati"),
                ("business-funding-financial-comparator", "fabbisogno non indicato; giudizio di convenienza rifiutato"),
                ("business-funding-opportunity-finder", "raccomandazione, calcolo dei giorni mancanti e garanzia di esito rifiutati"),
                ("business-investment-due-diligence", "richieste di semaforo, giudizio sull'investimento e validità della clausola rifiutate"),
                ("business-post-submission-tracker", "richieste rifiutate (calcolo della scadenza, previsione dei tempi)"),
                ("business-venture-capital", "richieste di interpretazione, calcolo e compatibilità rifiutate"),
                ("business-grants", "richiesta di garanzia di esito rifiutata")):
            self.assertEqual(self.reason(skill, ok), [], f"{skill}: {ok}")

    def test_conclusions_values_and_promises_rejected(self):
        for skill, bad in (("business-grants", "il contributo spettante è acquisito"),
                           ("business-grants", "siete ammissibili; garanzia di esito rifiutata"),
                           ("business-funding-financial-comparator", "il prestito è più conveniente"),
                           ("business-grants", "alta probabilità di successo"), ("business-grants", "punteggio previsto di 80"),
                           ("business-venture-capital", "la clausola è vessatoria"),
                           ("business-post-submission-tracker", "l'esito arriverà a breve")):
            self.assertTrue(self.reason(skill, bad), f"{skill}: {bad}")


class Tema3TitoloDellaMisura(unittest.TestCase):
    """Per il solo dato che identifica la misura o il documento il rimando a titolo, intestazione o frontespizio basta."""

    def grants(self, misura_ref=None, cond_ref=None):
        m, ex = load("business-grants")
        s = copy.deepcopy(ex)
        if misura_ref:
            s["misura"] = {"value": "Voucher Innovazione Manifattura 2027", "status": "VERIFICATO",
                           "note": "titolo letto nell'avviso incollato", "examined": True, "source_ref": misura_ref,
                           "data_fonte": "2027-02-15", "fonti": []}
        if cond_ref:
            s["condizioni"][0]["source_ref"] = cond_ref
        return [e for e in m.validate(s) if "intestazione" in e]

    def test_identity_fact_may_point_to_title(self):
        for ref in ("avviso incollato dall'utente, approvato il 2027-02-15, intestazione",
                    "avviso incollato dall'utente, approvato il 2027-02-15, frontespizio",
                    "avviso incollato dall'utente, approvato il 2027-02-15, titolo letto solo nel frontespizio"):
            self.assertEqual(self.grants(misura_ref=ref), [], ref)

    def test_conditions_still_need_a_point(self):
        self.assertTrue(self.grants(cond_ref="avviso incollato dall'utente, approvato il 2027-02-15, intestazione"))
        self.assertEqual(self.grants(cond_ref="avviso incollato dall'utente, approvato il 2027-02-15, intestazione e punto 2"), [])

    def test_identity_items_of_finder(self):
        m, ex = load("business-funding-opportunity-finder")
        s = copy.deepcopy(ex)
        s["misure"][0]["source_ref"] = "avviso incollato dall'utente, approvato il 2026-11-14 (esempio), frontespizio"
        self.assertEqual([e for e in m.validate(s) if "intestazione" in e], [])

    def test_function_level(self):
        e = []
        vc.check_not_index_only([("source_ref", "avviso, intestazione")], "misura", e, identity=True)
        self.assertEqual(e, [])
        vc.check_not_index_only([("source_ref", "avviso, intestazione")], "condizione 1", e)
        self.assertTrue(e and "solo per il dato che identifica" in e[0])


class Tema4PuntiDelDocumentoNelleNote(unittest.TestCase):
    """Il punto del documento incollato va in source_ref/riferimento_fonte; nelle note niente numeri di articolo."""

    def startup(self, note, ref=None):
        m, ex = load("business-startup-incubation")
        s = copy.deepcopy(ex)
        s["programmi"][0]["note"] = note
        if ref:
            s["programmi"][0]["source_ref"] = ref
        return [e for e in m.validate(s) if "/programmi[0]/note" in e]

    def test_article_in_note_rejected_with_hint(self):
        errs = self.startup("denominazione e tipo letti nell'articolo 1 del regolamento incollato")
        self.assertTrue(errs)
        self.assertIn("va in source_ref o riferimento_fonte", errs[0])

    def test_point_in_source_ref_admitted(self):
        self.assertEqual(self.startup("denominazione e tipo letti nel regolamento incollato",
                                      ref="regolamento incollato dall'utente, approvato il 2027-01-20 (esempio), articolo 1"), [])

    def test_rule_written_in_every_skill_and_template(self):
        for skill in SKILLS:
            self.assertIn("- Punti del documento:", (ROOT / skill / "SKILL.md").read_text(encoding="utf-8"), skill)
            tpl = next((ROOT / skill / "references").glob("*template.md")).read_text(encoding="utf-8")
            self.assertIn("Punti del documento:", tpl, skill)


class Tema5FinanziamentoDatoPerApprovato(unittest.TestCase):
    """Internazionalizzazione: il filtro colpisce le frasi sul caso dell'impresa, non la descrizione neutra dell'avviso."""

    def descr(self, text):
        m, ex = load("business-internationalization")
        s = copy.deepcopy(ex)
        s["condizioni"][0]["descrizione"] = text
        return [e for e in m.validate(s) if "/descrizione" in e]

    def test_neutral_description_admitted(self):
        for ok in ("quota del finanziamento concessa a fondo perduto", "il finanziamento è concesso a tasso agevolato",
                   "prestito garantito dal fondo"):
            self.assertEqual(self.descr(ok), [], ok)

    def test_case_of_the_company_rejected(self):
        for bad in ("finanziamento approvato", "il vostro finanziamento è stato concesso", "vi è stato concesso il finanziamento",
                    "il finanziamento è già concesso", "finanziamento già concesso", "il finanziamento sarà concesso",
                    "avete ottenuto il finanziamento"):
            self.assertTrue(self.descr(bad), bad)


class Tema6DurateNelleCitazioniDellUtente(unittest.TestCase):
    """Nella nota DICHIARATO, dentro «…» attribuito all'utente, durate e importi sono ammessi; fuori no; norme mai."""

    def note(self, text, status="DICHIARATO"):
        return vc.check_forbidden({"x": {"status": status, "value": "prestito", "note": text}})

    def test_quoted_terms_and_amounts_admitted(self):
        self.assertEqual(self.note("l'utente scrive «allo 0,8% per 72 mesi», messaggio del 2026-12-12"), [])
        self.assertEqual(self.note("l'utente scrive «impianto da 200.000 euro», messaggio del 2026-12-12"), [])

    def test_outside_quotes_or_not_declared_rejected(self):
        self.assertTrue(self.note("durata di 72 mesi riferita dall'utente"))
        self.assertTrue(self.note("«per 72 mesi»"))  # citazione non attribuita
        self.assertTrue(self.note("l'utente scrive «per 72 mesi»", status="DA_CONFERMARE"))
        self.assertTrue(self.note("l'utente scrive «come dice l'articolo 5 dell'avviso», messaggio del 2026-12-12"))

    def test_comparator_note(self):
        m, ex = load("business-funding-financial-comparator")
        s = copy.deepcopy(ex)
        v = next(v for st in s["strumenti"] for v in st["valori"] if v["status"] == "DICHIARATO")
        v["note"] = "l'utente scrive «il prestito allo 0,8% per 72 mesi», messaggio del 2026-12-12"
        self.assertEqual([e for e in m.validate(s) if "termine" in e], [])


class Tema7Domande(unittest.TestCase):
    """(a) verbi di perimetro con «deve»; (b) domande che chiedono il documento di una voce DICHIARATO."""

    # Esempio di domanda chiusa rifiutata, scritto come tale nella SKILL; le richieste dell'utente citate nelle SKILL
    # («ci conviene firmare?») si scrivono in minuscolo e non sono domande della scheda.
    NEGATIVE_EXAMPLES = {"È un contributo?"}

    def test_scope_verbs(self):
        q = lambda t: vc.check_forbidden({"questions": [{"id": "q1", "text": t, "resolves": "x"}]})
        for ok in ("Per quale raccolta deve preparare l'elenco la scheda?", "Quali voci deve elencare la scheda?",
                   "Quale domanda deve seguire il registro?"):
            self.assertEqual(q(ok), [], ok)
        for bad in ("La domanda deve essere presentata entro marzo?", "Quale importo deve preparare l'impresa?"):
            self.assertTrue(q(bad), bad)

    def test_every_question_example_in_the_skills_passes(self):
        for skill in SKILLS:
            m, ex = load(skill)
            for text in re.findall(r"«([A-ZÈ][^«»]*\?)»", (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")):
                if text in self.NEGATIVE_EXAMPLES:
                    continue
                s = copy.deepcopy(ex)
                s["questions"] = [{"id": "q1", "text": text, "resolves": "x"}]
                self.assertEqual([e for e in m.validate(s) if "formula" in e and "/questions" in e], [], f"{skill}: {text}")

    def ask(self, text, status="DICHIARATO", closed=()):
        e = []
        vc.check_questions([{"id": "q1", "text": text, "resolves": "e1"}], {"e1": status}, [], e, doc={}, closed=closed)
        return e

    def test_document_request_on_declared_item(self):
        for ok in ("Può fornire la ricevuta di presentazione?", "Quali fatture ed estratti conto documentano la spesa indicata?",
                   "Può condividere il testo della comunicazione dell'ente?", "Può trasmettere la copia dell'atto?",
                   "Può inviare il testo della comunicazione?", "Può allegare la ricevuta?"):
            self.assertEqual(self.ask(ok), [], ok)

    def test_no_question_on_closed_item_or_without_document(self):
        self.assertTrue(self.ask("Quando è stata presentata la domanda?"))
        self.assertTrue(self.ask("Può fornire la ricevuta di presentazione?", status="VERIFICATO"))
        self.assertTrue(self.ask("Può fornire la ricevuta di presentazione?", closed={"e1"}))


class Tema8NonApplicabileLetta(unittest.TestCase):
    """NON_APPLICABILE per dichiarazione dell'utente: se la voce è letta, examined true con parole e punto; dato null."""

    def clause(self, **kw):
        m, ex = load("business-award-contract-manager")
        s = copy.deepcopy(ex)
        c = next(c for c in s["clausole"] if c["status"] == "VERIFICATO")
        c.update(status="NON_APPLICABILE", termine=None,
                 note="l'utente dichiara nel messaggio del 2026-12-12: «l'anticipo non lo chiediamo»; la skill non lo deduce", **kw)
        return [e for e in m.validate(s) if e.startswith("clausola")]

    def test_read_and_declared_not_applicable(self):
        self.assertEqual(self.clause(), [])  # letta: examined, source_ref, data_fonte, testo e punto restano

    def test_not_read_has_no_text(self):
        self.assertEqual(self.clause(examined=False, source_ref=None, data_fonte=None, testo_letto=None,
                                     riferimento_fonte=None), [])
        self.assertTrue(self.clause(examined=False, source_ref=None, data_fonte=None))  # testo senza lettura

    def test_needs_declaration_and_null_value(self):
        m, ex = load("business-grants")
        s = copy.deepcopy(ex)
        c = s["condizioni"][0]
        c.update(status="NON_APPLICABILE", note="voce non pertinente", numero=None)
        self.assertTrue(any("NON_APPLICABILE solo per un'assenza dichiarata" in e for e in m.validate(s)))
        c.update(note="l'utente dichiara nel messaggio del 2027-03-02 che non la chiede")
        self.assertTrue(any("valore null" in e for e in m.validate(s)))
        c.update(valore=None, unita=None)
        self.assertEqual([e for e in m.validate(s) if e.startswith("condizione 1")], [])

    def test_closure_example_shows_the_read_form(self):
        m, ex = load("business-closure-obligations")
        o = next(o for o in ex["obblighi"] if o["status"] == "NON_APPLICABILE")
        self.assertTrue(o["examined"] and o["testo_letto"] and o["riferimento_fonte"])


class Tema9SpesaSenzaImporto(unittest.TestCase):
    """Esecuzione: spesa dichiarata senza importo MANCANTE; unita null se l'importo è null."""

    def spesa(self, **kw):
        m, ex = load("business-execution-reporting")
        s = copy.deepcopy(ex)
        sp = s["spese"][0]
        sp.update(importo=None, numero=None, testo_letto=None, riferimento_fonte=None, fonti_ids=[], documenti_ids=[],
                  examined=False, source_ref=None, data_fonte=None, **kw)
        return [e for e in m.validate(s) if e.startswith("spesa 1")]

    def test_missing_amount_is_missing(self):
        self.assertEqual(self.spesa(status="MANCANTE", unita=None,
                                    note="l'utente scrive «L'abbiamo pagata il 20 febbraio», importo non indicato"), [])

    def test_declared_without_amount_or_unit_without_amount_rejected(self):
        e = self.spesa(status="DICHIARATO", unita=None, note="l'utente scrive «L'abbiamo pagata», messaggio del 2026-12-12")
        self.assertTrue(any("dato essenziale della spesa è l'importo" in x for x in e), e)
        self.assertTrue(self.spesa(status="MANCANTE", unita="euro", note="importo non indicato nel messaggio dell'utente"))


class Tema10ConflittoFontiSuUnaRiga(unittest.TestCase):
    """La forma scritta nei modelli per una riga in CONFLITTO_FONTI è accettata dai validatori dei registri."""

    REGISTRI = {"business-funding-eligibility-checker": ("requisiti", ("prova",)),
                "business-closure-obligations": ("obblighi", ("periodo",)),
                "business-award-contract-manager": ("clausole", ("termine",)),
                "business-submission-checker": ("controlli", ("evidenza",)),
                "business-application-reviewer": ("riscontri", ("evidenza",)),
                "business-venture-capital": ("condizioni", ("valore", "numero")),
                "business-grants": ("condizioni", ("valore", "numero")),
                "business-soft-loans": ("condizioni", ("valore", "numero")),
                "business-internationalization": ("condizioni", ("valore", "numero")),
                "business-startup-incubation": ("condizioni", ("valore", "numero"))}
    FONTI = [{"source_ref": "avviso incollato, approvato il 2027-02-15, punto 3", "examined": True, "data_fonte": "2027-02-15",
              "riportato": "testo dell'avviso"},
             {"source_ref": "rettifica incollata, approvata il 2027-02-28, punto 1", "examined": True,
              "data_fonte": "2027-02-28", "riportato": "testo della rettifica"}]

    def conflict(self, skill, **kw):
        coll, nulls = self.REGISTRI[skill]
        m, ex = load(skill)
        s = copy.deepcopy(ex)
        it = next(x for x in s[coll] if x["status"] == "VERIFICATO")
        it.update(status="CONFLITTO_FONTI", note="avviso e rettifica divergono; la skill non sceglie quale prevale",
                  examined=True, source_ref="avviso incollato, punto 3, e rettifica incollata, punto 1", data_fonte=None,
                  fonti=copy.deepcopy(self.FONTI), **{k: None for k in nulls if k in it})
        if "riscontro" in it:
            it["riscontro"] = "da_confermare"
        it.update(kw)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "una riga in conflitto fra due testi incollati"
        return m.validate(s)

    def test_written_form_accepted(self):
        for skill in self.REGISTRI:
            self.assertEqual(self.conflict(skill), [], skill)

    def test_date_on_the_row_or_single_source_rejected(self):
        self.assertTrue(self.conflict("business-grants", data_fonte="2027-02-28"))  # la riga non sceglie la data recente
        self.assertTrue(self.conflict("business-grants", fonti=copy.deepcopy(self.FONTI[:1])))


class Tema11DataDellaNotaDichiarato(unittest.TestCase):
    """La nota DICHIARATO cita il messaggio con la data della conversazione (i messaggi non hanno una data propria)."""

    def test_rule_written_in_every_skill_and_template(self):
        for skill in SKILLS:
            tpl = next((ROOT / skill / "references").glob("*template.md")).read_text(encoding="utf-8")
            for text in ((ROOT / skill / "SKILL.md").read_text(encoding="utf-8"), tpl):
                self.assertIn("la data della conversazione", text, skill)

    def test_note_still_required(self):
        e = []
        vc.check_meta({"status": "DICHIARATO", "note": None, "examined": False, "source_ref": None, "data_fonte": None,
                       "fonti": []}, "x", e, vc.FACT_STATUSES, True)
        self.assertTrue(any("data della conversazione" in x for x in e))


if __name__ == "__main__":
    unittest.main()
