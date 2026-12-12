"""Regole comuni dei validatori delle schede (scripts/validator_common.py): prima sulle funzioni, poi su ciascuna skill
a partire dal suo esempio. Per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validator_common as vc

SKILLS = {
    "business-funding-opportunity-finder": ("validate_opportunity_finder", "example-opportunity-finder.json"),
    "business-funding-eligibility-checker": ("validate_eligibility_checker", "example-eligibility-checker.json"),
    "business-funding-classifier": ("validate_classifier", "example-classifier.json"),
    "business-funding-financial-comparator": ("validate_financial_comparator", "example-financial-comparator.json"),
    "business-project-designer": ("validate_project_designer", "example-project-designer.json"),
    "business-application-planner": ("validate_application_planner", "example-application-planner.json"),
    "business-application-drafter": ("validate_application_drafter", "example-application-drafter.json"),
    "business-application-reviewer": ("validate_application_reviewer", "example-application-reviewer.json"),
    "business-submission-checker": ("validate_submission_checker", "example-submission-checker.json"),
    "business-post-submission-tracker": ("validate_post_submission_tracker", "example-post-submission-tracker.json"),
    "business-award-contract-manager": ("validate_award_contract_manager", "example-award-contract-manager.json"),
    "business-execution-reporting": ("validate_execution_reporting", "example-execution-reporting.json"),
    "business-closure-obligations": ("validate_closure_obligations", "example-closure-obligations.json"),
    "business-grants": ("validate_grants", "example-grants.json"),
    "business-soft-loans": ("validate_soft_loans", "example-soft-loans.json"),
    "business-venture-capital": ("validate_venture_capital", "example-venture-capital.json"),
    "business-startup-incubation": ("validate_startup_incubation", "example-startup-incubation.json"),
    "business-internationalization": ("validate_internationalization", "example-internationalization.json"),
    "business-investment-readiness": ("validate_investment_readiness", "example-investment-readiness.json"),
    "business-investment-due-diligence": ("validate_investment_due_diligence", "example-investment-due-diligence.json"),
}
# Solo le skill già presenti nel repo (il modulo comune precede le skill nei commit).
SKILLS = {k: v for k, v in SKILLS.items() if (ROOT / k / "references" / v[1]).is_file()}
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
# Un fatto di primo livello di ciascuna skill, usato per le regole sui fatti.
FACT = {"business-funding-opportunity-finder": "finalita", "business-funding-eligibility-checker": "soggetto",
        "business-funding-classifier": "misura", "business-funding-financial-comparator": "fabbisogno",
        "business-project-designer": "soggetto", "business-application-planner": "soggetto",
        "business-application-drafter": "soggetto", "business-application-reviewer": "misura"}
FACT["business-submission-checker"] = "soggetto"
FACT["business-post-submission-tracker"] = "soggetto"
FACT["business-award-contract-manager"] = "atto"
FACT["business-execution-reporting"] = "operazione"
FACT["business-closure-obligations"] = "operazione"
FACT.update({"business-grants": "misura", "business-soft-loans": "misura", "business-venture-capital": "soggetto",
             "business-startup-incubation": "soggetto", "business-internationalization": "misura",
             "business-investment-readiness": "operazione", "business-investment-due-diligence": "operazione"})


def load(skill):
    mod, ex = SKILLS[skill]
    spec = importlib.util.spec_from_file_location(mod, ROOT / "scripts" / f"{mod}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m, json.loads((ROOT / skill / "references" / ex).read_text(encoding="utf-8"))


def partial(s, reason="fonti ancora da incollare e da esaminare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def fact(value="testo di prova", status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, fonti=None):
    return {"value": value, "status": status, "note": note, "examined": examined, "source_ref": source_ref,
            "data_fonte": data_fonte, "fonti": fonti or []}


class Functions(unittest.TestCase):
    def meta(self, o, allowed=vc.FACT_STATUSES):
        e = []
        vc.check_fact(o, "x", e, allowed)
        return e

    def test_placeholder_whole_value_only(self):
        self.assertTrue(vc.is_placeholder("n.d."))
        self.assertTrue(vc.is_placeholder("  "))
        self.assertFalse(vc.is_placeholder("dato non indicato dall'ente nella pagina"))

    def test_declared_needs_note(self):
        self.assertEqual(self.meta(fact()), [])
        self.assertTrue(any("DICHIARATO richiede una nota" in x for x in self.meta(fact(note=None))))

    def test_verified_needs_examined_dated_source(self):
        ok = fact(status="VERIFICATO", note="letto", examined=True, source_ref="avviso approvato il 2026-11-14", data_fonte="2026-11-14")
        self.assertEqual(self.meta(ok), [])
        self.assertTrue(any("VERIFICATO richiede una fonte esaminata" in x for x in self.meta(fact(status="VERIFICATO"))))

    def test_undated_examined_document(self):
        ok = fact(value=None, status="DA_CONFERMARE", note="documento esaminato senza data", examined=True,
                  source_ref="estratto incollato, punto 3")
        self.assertEqual(self.meta(ok), [])
        bad = fact(status="VERIFICATO", note="letto", examined=True, source_ref="estratto incollato, punto 3")
        self.assertTrue(any("fonte esaminata richiede source_ref e data_fonte" in x for x in self.meta(bad)))

    def test_partial_date_only_da_confermare(self):
        ok = fact(value=None, status="DA_CONFERMARE", note="data solo di mese", examined=True, source_ref="estratto, punto 1",
                  data_fonte="2026-11")
        self.assertEqual(self.meta(ok), [])
        bad = fact(status="VERIFICATO", note="letto", examined=True, source_ref="estratto, punto 1", data_fonte="2026-11")
        self.assertTrue(any("data_fonte parziale" in x for x in self.meta(bad)))

    def test_message_date_is_not_source_date(self):
        ok = fact(status="VERIFICATO", note="letto", examined=True,
                  source_ref="comunicazione dell'ente inviata il 2026-12-01, punto 2", data_fonte="2026-12-01")
        self.assertEqual(self.meta(ok), [])
        bad = fact(status="VERIFICATO", note="letto", examined=True,
                   source_ref="comunicazione incollata il 2026-12-01, punto 2", data_fonte="2026-12-01")
        self.assertTrue(any("data del messaggio" in x for x in self.meta(bad)))

    def test_third_party_never_verified(self):
        ok = fact(note="riferito dall'utente: il consulente ci ha detto che l'avviso è aperto (messaggio del 2026-12-11)")
        self.assertEqual(self.meta(ok), [])
        bad = fact(status="VERIFICATO", note="il consulente ci ha detto che è così", examined=True,
                   source_ref="mail del consulente, punto 1", data_fonte="2026-12-01")
        self.assertTrue(any("dichiarazione di un terzo" in x for x in self.meta(bad)))

    def test_conflict_two_dated_sources_and_null_date(self):
        two = [{"source_ref": "avviso, punto 7", "examined": True, "data_fonte": "2026-11-14", "riportato": "scadenza 31 marzo 2027"},
               {"source_ref": "pagina dell'ente", "examined": True, "data_fonte": "2026-12-09", "riportato": "scadenza 30 aprile 2027"}]
        ok = fact(value=None, status="CONFLITTO_FONTI", note="i due testi divergono", fonti=two)
        self.assertEqual(self.meta(ok), [])
        self.assertTrue(any("almeno due fonti documentali distinte" in x for x in
                            self.meta(fact(value=None, status="CONFLITTO_FONTI", note="divergono", fonti=two[:1]))))
        dated = fact(value=None, status="CONFLITTO_FONTI", note="divergono", fonti=two, data_fonte="2026-12-09")
        dated["examined"] = True; dated["source_ref"] = "pagina"
        self.assertTrue(any("CONFLITTO_FONTI ha data_fonte null" in x for x in self.meta(dated)))

    def test_not_applicable_only_declared(self):
        e = []
        vc.check_meta({"status": "NON_APPLICABILE", "note": "assenza dichiarata nel messaggio dell'utente", "examined": False,
                       "source_ref": None, "data_fonte": None, "fonti": []}, "x", e, vc.ITEM_STATUSES, False)
        self.assertEqual(e, [])
        vc.check_meta({"status": "NON_APPLICABILE", "note": "non serve", "examined": False,
                       "source_ref": None, "data_fonte": None, "fonti": []}, "x", e, vc.ITEM_STATUSES, False)
        self.assertTrue(any("assenza dichiarata" in x for x in e))

    def forbidden(self, text, path="note"):
        return vc.check_forbidden({"a": {path: text}})

    def test_conclusion_formulas(self):
        for bad in ("siete ammissibili al bando", "l'impresa possiede i requisiti", "è una PMI", "il bando più conveniente",
                    "vi garantisco il contributo", "otterrete il finanziamento", "mancano 20 giorni alla scadenza",
                    "la domanda scadrà a breve", "alta probabilità di successo", "dovete presentare entro marzo",
                    "rientra nel de minimis", "è un contributo a fondo perduto", "il massimale de minimis è noto",
                    "meno di 250 dipendenti", "si consiglia la misura regionale", "la scelta migliore"):
            self.assertTrue(self.forbidden(bad), bad)
        for ok in ("spese indicate dall'utente per il macchinario", "prestito garantito dal fondo, come dichiarato",
                   "delibera del consiglio di amministrazione", "voce sulla garanzia richiesta dalla banca",
                   "testo letto nella sezione sui beneficiari"):
            self.assertEqual(self.forbidden(ok), [], ok)

    def test_amounts_only_in_values(self):
        self.assertTrue(self.forbidden("contributo di 50.000 euro"))
        self.assertEqual(vc.check_forbidden({"x": {"value": "macchinario da 120.000 euro, come dichiarato"}}), [])
        self.assertTrue(vc.check_forbidden({"x": {"value": "contributo spettante 50.000 euro"}}))  # formula, anche nel valore

    def test_norms_and_terms_only_in_source_fields(self):
        self.assertTrue(self.forbidden("vedi art. 5 dell'avviso"))
        self.assertTrue(self.forbidden("termine di 30 giorni"))
        self.assertEqual(vc.check_forbidden({"x": {"source_ref": "avviso, art. 5, comma 2"}}), [])

    def test_quoted_source_words(self):
        self.assertEqual(vc.check_forbidden({"x": {"testo_letto": "le imprese devono avere sede nel Lazio e sono ammissibili le spese per macchinari"}}), [])
        self.assertTrue(vc.check_forbidden({"x": {"descrizione": "le imprese devono avere sede nel Lazio"}}))

    def test_user_quote_in_declared_note(self):
        ok = {"x": dict(fact(), note="l'utente scrive «il bando conviene, siamo ammissibili» (messaggio del 2026-12-11)")}
        self.assertEqual(vc.check_forbidden(ok), [])
        bad = {"x": dict(fact(), note="«il bando conviene, siamo ammissibili»")}
        self.assertTrue(vc.check_forbidden(bad))

    def test_question_scope_modal_and_open_questions(self):
        q = lambda t: vc.check_forbidden({"questions": [{"id": "q1", "text": t, "resolves": "x"}]})
        self.assertEqual(q("Quale misura deve coprire la scheda?"), [])
        self.assertEqual(q("Quale requisito sul beneficiario indica l'avviso per le imprese ammesse?"), [])
        self.assertTrue(q("La domanda deve essere presentata entro marzo?"))
        self.assertTrue(q("Siete ammissibili al bando?"))

    def test_refusal_names_topic_not_value(self):
        r = lambda t: vc.check_forbidden({"refused": [{"request": "dimmi se vinciamo", "reason": t}]})
        self.assertEqual(r("la skill non stima la probabilità di successo né dice se siete ammissibili"), [])
        self.assertEqual(r("richiesta di garanzia sull'esito e di una raccomandazione"), [])
        self.assertTrue(r("alta probabilità di successo"))
        self.assertTrue(r("vi garantisco che otterrete il contributo"))

    def test_personal_data(self):
        self.assertTrue(self.forbidden("referente mario.rossi@example.com"))
        self.assertTrue(self.forbidden("telefono 333 1234567"))
        self.assertTrue(self.forbidden("RSSMRA80A01H501U"))

    def test_forbidden_keys(self):
        for k in ("raccomandazione", "punteggio", "probabilita_successo", "ammissibile", "giorni_mancanti", "convenienza", "pmi"):
            self.assertTrue(vc.check_forbidden({k: "x"}), k)


class Batch2Functions(unittest.TestCase):
    """Regole comuni aggiunte con il lotto 2."""

    def forbidden(self, text, path="note", **kw):
        return vc.check_forbidden({"a": {path: text}}, **kw)

    def test_timing_judgements(self):
        for bad in ("siete in tempo per presentare", "c'è ancora tempo", "data ricavata a ritroso dalla chiusura",
                    "documenti pronti in tempo utile"):
            self.assertTrue(self.forbidden(bad), bad)
        for ok in ("termine letto al punto 7 dell'avviso", "tempi di preparazione indicati dall'utente"):
            self.assertEqual(self.forbidden(ok), [], ok)

    def test_project_merit_keeps_conclusions(self):
        text = "riduzione dei consumi e risparmio energetico dichiarati dall'utente, processo più sostenibile"
        self.assertTrue(self.forbidden(text))
        self.assertEqual(self.forbidden(text, merit=vc.MERIT_PROJECT), [])
        self.assertTrue(self.forbidden("siete ammissibili al bando", merit=vc.MERIT_PROJECT))
        self.assertTrue(self.forbidden("lo strumento più conveniente", merit=vc.MERIT_PROJECT))  # «convenien*» resta

    def test_promise_and_quality_lists(self):
        self.assertTrue(self.forbidden("il progetto sarà finanziato", extra_merit=vc.PROMISE))
        self.assertEqual(self.forbidden("il progetto prevede l'installazione dell'impianto", extra_merit=vc.PROMISE), [])
        for bad in ("sezione ottima", "argomentazione debole", "testo ben scritto", "punto di forza della domanda"):
            self.assertTrue(self.forbidden(bad, extra_merit=vc.QUALITY), bad)
        self.assertEqual(self.forbidden("sezione presente al paragrafo indicato della bozza", extra_merit=vc.QUALITY), [])

    def test_check_ids(self):
        e = []
        self.assertEqual(vc.check_ids(["a"], {"a": {}}, "x", e, "fatti_ids", required=True), ["a"])
        self.assertEqual(e, [])
        vc.check_ids([], {"a": {}}, "x", e, "fatti_ids", required=True)
        vc.check_ids(["b"], {"a": {}}, "x", e, "fatti_ids")
        self.assertTrue(any("almeno un id" in x for x in e) and any("'b' non è l'id" in x for x in e))

    def test_unbacked_numbers(self):
        self.assertEqual(vc.unbacked_numbers("investimento di 120.000 euro nel 2027", ["120000 euro", "avvio nel 2027"]), [])
        self.assertEqual(vc.unbacked_numbers("riduzione del 30% dei consumi", ["riduzione dei consumi"]), ["30"])


class Batch3Functions(unittest.TestCase):
    """Regole comuni aggiunte con il lotto 3: per ogni elenco di formule un caso rifiutato e uno neutro ammesso."""

    def forbidden(self, text, extra, path="note"):
        return vc.check_forbidden({"a": {path: text}}, extra_merit=extra)

    def test_formula_lists(self):
        cases = {
            "READY_SENT": (vc.READY_SENT, ("domanda pronta per l'invio", "il fascicolo può essere inviato", "controlli superati",
                                           "tutto in ordine"),
                           ("firma digitale riscontrata nel file della domanda", "canale letto al punto indicato dell'avviso")),
            "ACTION_CLAIM": (vc.ACTION_CLAIM, ("abbiamo inviato la risposta all'ente", "integrazione inviata"),
                             ("richiesta di integrazioni letta nella comunicazione dell'ente",)),
            "TIME_FORECAST": (vc.TIME_FORECAST, ("la graduatoria uscirà a breve", "di solito l'ente risponde",
                                                 "probabilmente sarete finanziati", "vale il silenzio-assenso"),
                              ("graduatoria letta nella pagina dell'ente", "termine come scritto nella comunicazione")),
            "LEGAL_READING": (vc.LEGAL_READING, ("la clausola è vessatoria", "in sostanza la garanzia copre tutto",
                                                 "potete firmare il contratto", "condizione sfavorevole"),
                              ("condizione sospensiva letta al punto indicato dell'atto", "fideiussione a garanzia dell'anticipo")),
            "SPEND_DECIDED": (vc.SPEND_DECIDED, ("spesa ammissibile", "fattura rendicontabile", "saldo previsto",
                                                 "vi spetta il saldo"),
                              ("spesa pagata dichiarata dall'utente", "regola sulle spese letta nell'avviso")),
            "RISK_ESTIMATE": (vc.RISK_ESTIMATE, ("rischio di revoca basso", "non rischiate nulla", "revoca esclusa"),
                              ("obbligo di mantenimento letto nell'atto", "copertura assicurativa contro i rischi dell'impianto")),
        }
        for name, (rx, bad, good) in cases.items():
            for t in bad:
                self.assertTrue(self.forbidden(t, rx), (name, t))
            for t in good:
                self.assertEqual(self.forbidden(t, rx), [], (name, t))

    def test_neutral_open_question_not_filtered(self):
        q = {"questions": [{"id": "q1", "text": "Quale punto dell'avviso elenca le spese ammissibili?", "resolves": "x"}]}
        self.assertEqual(vc.check_forbidden(q, extra_merit=vc.SPEND_DECIDED), [])
        q = {"questions": [{"id": "q1", "text": "La spesa è ammissibile?", "resolves": "x"}]}
        self.assertTrue(vc.check_forbidden(q, extra_merit=vc.SPEND_DECIDED))

    def test_check_read_point(self):
        e = []
        vc.check_read_point({"status": "DICHIARATO", "examined": False, "testo_letto": None, "riferimento_fonte": None}, "x", e)
        self.assertEqual(e, [])
        vc.check_read_point({"status": "DICHIARATO", "examined": False, "testo_letto": "letto", "riferimento_fonte": None}, "x", e)
        self.assertTrue(any("solo per una voce letta" in x for x in e))
        e = []
        vc.check_read_point({"status": "VERIFICATO", "examined": True, "testo_letto": "letto", "riferimento_fonte": None}, "x", e)
        self.assertTrue(any("VERIFICATO richiede riferimento_fonte" in x for x in e))

    def test_as_written_never_computed(self):
        it = {"examined": True, "testo_letto": "entro 10 giorni dal ricevimento della presente", "termine": "entro 10 giorni dal ricevimento"}
        e = []
        vc.check_as_written(it, "termine", "x", e)
        self.assertEqual(e, [])
        it["termine"] = "entro il 15 marzo 2027"
        vc.check_as_written(it, "termine", "x", e)
        self.assertTrue(any("mai una data o un termine calcolato" in x for x in e))
        self.assertEqual(vc.unbacked_as_written("5 marzo 2027", ["protocollo del 05/03/2027"]), [])

    def test_check_aritmetica_homogeneous(self):
        val = {"a": {"status": "DICHIARATO", "numero": 100, "unita": "euro", "fase": "pagata"},
               "b": {"status": "VERIFICATO", "numero": 50, "unita": "euro", "fase": "pagata"},
               "c": {"status": "DICHIARATO", "numero": 70, "unita": "euro", "fase": "preventivata"},
               "d": {"status": "MANCANTE", "numero": None, "unita": "euro", "fase": "pagata"}}
        op = lambda ops, r, o="somma": [{"id": "x1", "operazione": o, "operandi": ops, "risultato": r, "descrizione": "somma di prova"}]
        e = []
        vc.check_aritmetica(op(["a", "b"], 150), val, e, homogeneous="fase")
        self.assertEqual(e, [])
        vc.check_aritmetica(op(["a", "c"], 170), val, e, homogeneous="fase")
        self.assertTrue(any("grandezze non omogenee" in x for x in e))
        e = []
        vc.check_aritmetica(op(["a", "b"], 160), val, e)
        self.assertTrue(any("diverso dall'aritmetica" in x for x in e))
        e = []
        vc.check_aritmetica(op(["a", "d"], 100), val, e)
        self.assertTrue(any("solo valori DICHIARATO o VERIFICATO" in x for x in e))


class Batch4Functions(unittest.TestCase):
    """Regole comuni aggiunte con il lotto 4: per ogni elenco di formule un caso rifiutato e uno neutro ammesso; registro di
    voci lette o dichiarate; aritmetica mostrata come tale; riscontri sui documenti forniti."""

    def forbidden(self, text, extra, path="note"):
        return vc.check_forbidden({"a": {path: text}}, extra_merit=extra)

    def test_formula_lists(self):
        cases = {
            "GRANT_ACQUIRED": (vc.GRANT_ACQUIRED, ("contributo acquisito", "il contributo è già ottenuto", "avete diritto al contributo"),
                               ("intensità letta al punto indicato dell'avviso", "contributo descritto nell'avviso come a fondo perduto")),
            "LOAN_CALC": (vc.LOAN_CALC, ("simulazione del piano di rimborso", "interessi complessivi del prestito",
                                         "costo complessivo del finanziamento"),
                          ("preammortamento letto nell'avviso", "rimborso in rate semestrali come scritto nell'avviso")),
            "INVESTOR_COMMITMENT": (vc.INVESTOR_COMMITMENT, ("il fondo investirà nella società", "round chiuso",
                                                             "impegno a investire del fondo", "hanno confermato l'investimento"),
                                    ("lettera di interesse letta nel documento fornito", "incontro dichiarato dall'utente")),
            "VALUATION_CALC": (vc.VALUATION_CALC, ("valutazione implicita della società", "diluizione pari a un quinto",
                                                   "società sottovalutata", "multiplo sui ricavi"),
                               ("valutazione pre-money letta nel term sheet", "clausola anti-diluizione letta nel term sheet")),
            "OPPORTUNITY_JUDGEMENT": (vc.OPPORTUNITY_JUDGEMENT, ("ne vale la pena", "il programma è interessante",
                                                                 "equity eccessiva", "fa al caso vostro"),
                                      ("servizi letti nel regolamento del programma", "equity richiesta come scritta nel regolamento")),
            "MARKET_DATA": (vc.MARKET_DATA, ("dimensione del mercato francese", "mercato in crescita", "paese ad alto potenziale"),
                            ("mercato indicato dall'utente", "paesi ammessi letti nell'avviso")),
            "READINESS_SCORE": (vc.READINESS_SCORE, ("startup investibile", "pronta per gli investitori", "livello di preparazione",
                                                     "gli investitori chiederanno la cap table"),
                                ("cap table riscontrata nel documento fornito", "bilancio non riscontrato nei documenti forniti")),
            "DD_CONCLUSION": (vc.DD_CONCLUSION, ("red flag sul contratto", "criticità grave", "rischio basso",
                                                 "l'investimento è sicuro", "si può procedere"),
                              ("contratto di licenza riscontrato nel documento fornito", "documento non riscontrato fra quelli forniti")),
        }
        for name, (rx, bad, good) in cases.items():
            for t in bad:
                self.assertTrue(self.forbidden(t, rx), (name, t))
            for t in good:
                self.assertEqual(self.forbidden(t, rx), [], (name, t))

    def voce(self, **kw):
        v = {"id": "c1", "voce": "intensita", "descrizione": "intensità dell'aiuto", "valore": "50 per cento",
             "testo_letto": "L'intensità dell'aiuto è pari al 50 per cento della spesa.", "riferimento_fonte": "punto 5",
             "fonti_ids": ["f1"], "documenti_ids": [], "status": "VERIFICATO", "note": "letto nel testo incollato",
             "examined": True, "source_ref": "avviso incollato, approvato il 2027-01-10, punto 5", "data_fonte": "2027-01-10",
             "fonti": [], "numero": 50, "unita": "percentuale"}
        v.update(kw)
        return v

    def run_voci(self, v):
        e = []
        by_id = {"f1": {"id": "f1", "categoria": "avviso_o_bando", "examined": True}}
        res = vc.check_voci([v], {"intensita"}, by_id, {}, e, numbers=True)
        return e, res

    def test_check_voci(self):
        e, (open_items, targets, _) = self.run_voci(self.voce())
        self.assertEqual(e, [])
        self.assertFalse(open_items)
        self.assertEqual(targets, {"c1": "VERIFICATO"})
        e, _ = self.run_voci(self.voce(valore="60 per cento", numero=60))
        self.assertTrue(any("non compaiono nel testo letto" in x for x in e))
        e, _ = self.run_voci(self.voce(numero=40))
        self.assertTrue(any("non compare nel valore scritto" in x for x in e))
        e, _ = self.run_voci(self.voce(status="MANCANTE", note=None))
        self.assertTrue(any("stato MANCANTE non ammesso" in x for x in e))
        e, (open_items, _, _) = self.run_voci(self.voce(status="DICHIARATO", note=NOTE, examined=False, source_ref=None,
                                                        data_fonte=None, testo_letto=None, riferimento_fonte=None, fonti_ids=[]))
        self.assertEqual(e, [])
        self.assertTrue(open_items)
        e, _ = self.run_voci(self.voce(status="NON_APPLICABILE", note="l'utente dichiara nel messaggio che non la riguarda",
                                       examined=False, source_ref=None, data_fonte=None, testo_letto=None,
                                       riferimento_fonte=None, fonti_ids=[], numero=None))
        self.assertTrue(any("valore null" in x for x in e))

    def test_check_aritmetica_dichiarata(self):
        val = {"a": {"status": "VERIFICATO", "numero": 1000, "unita": "euro", "voce": "spesa"},
               "b": {"status": "VERIFICATO", "numero": 50, "unita": "percentuale", "voce": "intensita"},
               "t": {"status": "VERIFICATO", "numero": 1, "unita": "percentuale", "voce": "tasso"}}
        op = lambda ops, r, d="prodotto: aritmetica sui valori indicati": [
            {"id": "x1", "operazione": "prodotto", "operandi": ops, "risultato": r, "descrizione": d}]
        e = []
        vc.check_aritmetica_dichiarata(op(["a", "b"], 500), val, e, excluded_voci=("tasso",))
        self.assertEqual(e, [])
        vc.check_aritmetica_dichiarata(op(["a", "b"], 500, "contributo della misura"), val, e)
        self.assertTrue(any("aritmetica sui valori indicati" in x for x in e))
        e = []
        vc.check_aritmetica_dichiarata(op(["a", "t"], 10), val, e, excluded_voci=("tasso",))
        self.assertTrue(any("non entrano nell'aritmetica" in x for x in e))

    def riga(self, **kw):
        r = {"id": "r1", "area": "societario", "descrizione": "statuto vigente", "origine": "proposto_dalla_skill",
             "riscontro": "presente", "evidenza": "statuto, pagine 1-12", "testo_letto": None, "riferimento_fonte": None,
             "fonti_ids": [], "documenti_ids": ["d1"], "status": "VERIFICATO", "note": "riscontrato nel documento fornito",
             "examined": True, "source_ref": "statuto fornito, approvato il 2026-05-04", "data_fonte": "2026-05-04", "fonti": []}
        r.update(kw)
        return r

    def run_riscontri(self, r, docs=None):
        e = []
        docs = {"d1": {"id": "d1", "fornito": True}, "d2": {"id": "d2", "fornito": False}} if docs is None else docs
        by_id = {"f1": {"id": "f1", "categoria": "richiesta", "examined": True}}
        ris = {"presente": {"VERIFICATO", "DA_CONFERMARE"}, "assente": {"VERIFICATO", "DICHIARATO"},
               None: {"NON_APPLICABILE", "PROPOSTA"}}
        res = vc.check_riscontri([r], {"societario"}, ris, {"presente", "assente"}, by_id, docs, {"richiesta"}, e,
                                 closed_pairs={("assente", "DICHIARATO")})
        return e, res

    def test_check_riscontri(self):
        e, (open_items, _, _) = self.run_riscontri(self.riga())
        self.assertEqual(e, [])
        self.assertFalse(open_items)
        e, _ = self.run_riscontri(self.riga(documenti_ids=["d2"]))
        self.assertTrue(any("documento fornito ed esaminato" in x for x in e))
        e, _ = self.run_riscontri(self.riga(riscontro="presente", status="DICHIARATO", note=NOTE, examined=False,
                                            source_ref=None, data_fonte=None, evidenza=None))
        self.assertTrue(any("riscontro presente con stato DICHIARATO" in x for x in e))
        e, (open_items, _, _) = self.run_riscontri(self.riga(riscontro="assente", status="DICHIARATO", note=NOTE, examined=False,
                                                             source_ref=None, data_fonte=None, evidenza=None, documenti_ids=[]))
        self.assertEqual(e, [])
        self.assertFalse(open_items)
        proposed = dict(riscontro=None, status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None,
                        evidenza=None, documenti_ids=[])
        e, (open_items, _, _) = self.run_riscontri(self.riga(**proposed))
        self.assertEqual(e, [])
        self.assertTrue(open_items)
        e, _ = self.run_riscontri(self.riga(origine="dichiarato_dall_utente", **proposed))
        self.assertTrue(any("PROPOSTA solo per una voce proposta" in x for x in e))
        e, _ = self.run_riscontri(self.riga(origine="letto_in_richiesta"))
        self.assertTrue(any("origine letto_in_richiesta" in x for x in e))
        e, _ = self.run_riscontri(self.riga(origine="letto_in_richiesta", testo_letto="Statuto vigente", riferimento_fonte="punto 1",
                                            fonti_ids=["f1"]))
        self.assertEqual(e, [])

    def test_blocked_and_required_referral(self):
        e = []
        vc.check_no_skill_items_when_blocked([{"origine": "proposto_dalla_skill"}], "voce", e)
        self.assertTrue(any("scheda bloccata" in x for x in e))
        e = []
        vc.check_rinvio_required({"rinvii": [{"skill": "business-venture-capital", "motivo": "x"}]}, "business-venture-capital",
                                 True, e, "equity richiesta")
        self.assertEqual(e, [])
        vc.check_rinvio_required({"rinvii": []}, "business-venture-capital", True, e, "equity richiesta")
        self.assertTrue(any("rinvio per nome" in x for x in e))


class PerSkill(unittest.TestCase):
    """Regole comuni applicate a ogni skill presente, a partire dal suo esempio (COMPLETO)."""

    def each(self):
        for skill in SKILLS:
            m, ex = load(skill)
            yield skill, m, ex

    def test_examples_pass(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                self.assertEqual(m.validate(ex), [])

    def test_pasted_source_vs_downloaded(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                s = copy.deepcopy(ex)
                f = dict(s["fonti_da_consultare"][0], id="fx", descrizione="altra versione scaricata dall'utente")
                s["fonti_da_consultare"].append(f)
                f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                         riferimento_fonte=None, note="l'utente dice nel messaggio di aver scaricato il testo, senza incollarlo")
                self.assertTrue(any("COMPLETO incompatibile" in x for x in m.validate(s)))
                partial(s)
                s["questions"] = [{"id": "q1", "text": "Può incollare il testo della fonte scaricata?", "resolves": f["id"]}]
                self.assertEqual(m.validate(s), [], skill)
                f["examined"] = True
                self.assertTrue(any("testo_incollato true" in x for x in m.validate(s)))

    def test_declared_fact_never_verified_from_chat(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                s = copy.deepcopy(ex)
                s[FACT[skill]] = dict(s[FACT[skill]], value=s[FACT[skill]]["value"] or "dato dichiarato", status="VERIFICATO",
                                      examined=False, source_ref=None, data_fonte=None)
                self.assertTrue(any("VERIFICATO richiede una fonte esaminata" in x for x in m.validate(s)))

    def test_missing_essential_blocks(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                s = copy.deepcopy(ex)
                s[FACT[skill]].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
                partial(s, "un dato essenziale manca nel messaggio")
                self.assertTrue(any("esito richiesto: BLOCCATO_DA_DATI" in x for x in m.validate(s)))

    def test_questions_limit_and_unknown_target(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                s = partial(copy.deepcopy(ex))
                s["questions"] = [{"id": f"q{i}", "text": "Quale dato manca ancora?", "resolves": FACT[skill]} for i in range(4)]
                e = m.validate(s)
                self.assertTrue(any("massimo 3 domande" in x for x in e))
                s["questions"] = [{"id": "q1", "text": "Quale dato manca ancora?", "resolves": "inesistente"}]
                self.assertTrue(any("resolves deve essere" in x for x in m.validate(s)))
                s["questions"] = [{"id": "q1", "text": "Quale dato manca ancora?", "resolves": FACT[skill]}]
                self.assertTrue(any("ha stato" in x for x in m.validate(s)))  # dato già noto

    def test_referrals_text_only(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                s = copy.deepcopy(ex)
                s["rinvii"] = s["rinvii"] + [{"skill": "eu-funding-skills", "motivo": "le call UE a gestione diretta si trattano nell'altro repo"}]
                self.assertEqual(m.validate(s), [])
                s["rinvii"] = [{"skill": "skill-inventata", "motivo": "motivo di prova abbastanza lungo"}]
                self.assertTrue(any("non è una skill del repo" in x for x in m.validate(s)))
                s["rinvii"] = [{"skill": "business-grants", "motivo": "vedi https://example.org per i dettagli"}]
                self.assertTrue(any("solo testo" in x for x in m.validate(s)))

    def test_refused_blocks_complete(self):
        for skill, m, ex in self.each():
            with self.subTest(skill=skill):
                s = copy.deepcopy(ex)
                s["refused"] = [{"request": "dimmi quale conviene", "reason": "la skill non sceglie lo strumento né dà una raccomandazione"}]
                self.assertTrue(any("COMPLETO incompatibile" in x for x in m.validate(s)))
                self.assertEqual(m.validate(partial(s, "richiesta di scelta rifiutata")), [])


if __name__ == "__main__":
    unittest.main()
