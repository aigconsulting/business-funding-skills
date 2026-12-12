"""Regole proprie di business-soft-loans: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vsl", ROOT / "scripts" / "validate_soft_loans.py")
vsl = importlib.util.module_from_spec(spec); spec.loader.exec_module(vsl)
EXAMPLE = json.loads((ROOT / "business-soft-loans/references/example-soft-loans.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-05-03"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano condizioni da leggere nel testo"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def cond(s, iid):
    return next(x for x in s["condizioni"] if x["id"] == iid)


def declared(c, **kw):
    c.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
             riferimento_fonte=None, fonti_ids=[], documenti_ids=[], **kw)
    return c


def no_avviso(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo consultato dall'utente e non incollato")
    s["condizioni"], s["aritmetica"] = [], []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'avviso non incollato: condizioni non leggibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso del Fondo?", "resolves": "f1"}]
    return s


class SoftLoans(unittest.TestCase):
    def errs(self, s):
        return vsl.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_without_pasted_notice_blocked(self):
        s = no_avviso(base())
        self.assertValid(s)
        partial(s, "testo dell'avviso non incollato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s = no_avviso(base()); s["questions"] = [{"id": "q1", "text": "Può incollare la scheda tecnica?", "resolves": "f2"}]
        self.assertRejected(s, "una domanda che ne chieda il testo")

    def test_declared_condition_open(self):
        s = base(); declared(cond(s, "l6"), valore="mezzo punto, ci ha detto la banca", numero=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "tasso riferito dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare il punto dell'avviso sul tasso agevolato?", "resolves": "l6"}]
        self.assertValid(s)
        s = no_avviso(base()); s["condizioni"] = [declared(cond(base(), "l9"), valore="due anni di preammortamento", numero=None)]
        self.assertValid(s)
        s["condizioni"][0].update(status="MANCANTE", note=None, valore=None, unita=None)
        self.assertRejected(s, "stato MANCANTE non ammesso")

    def test_value_as_written(self):
        s = base(); cond(s, "l8")["valore"] = "fino al 2035"
        self.assertRejected(s, "non compaiono nel testo letto")
        s = base(); cond(s, "l6")["numero"] = 0.4
        self.assertRejected(s, "non compare nel valore scritto")

    def test_distinct_items_with_unit(self):
        s = base(); cond(s, "l6")["unita"] = "euro"
        self.assertRejected(s, "voci distinte")
        s = base(); cond(s, "l9")["unita"] = "percentuale"
        self.assertRejected(s, "voci distinte")
        s = base(); cond(s, "l10")["voce"] = "rata_stimata"
        self.assertRejected(s, "voce 'rata_stimata' non ammessa")

    def test_no_rate_in_arithmetic(self):
        s = base(); s["aritmetica"] = [{"id": "a1", "operazione": "prodotto", "operandi": ["l3", "l6"], "risultato": 2500,
                                        "descrizione": "prodotto dell'importo massimo per il tasso letto: aritmetica sui valori indicati"}]
        self.assertRejected(s, "non entrano nell'aritmetica")
        s = base(); s["aritmetica"][0]["descrizione"] = "importo della quota agevolata"
        self.assertRejected(s, "aritmetica sui valori indicati")
        s = base(); s["aritmetica"] = [{"id": "a1", "operazione": "somma", "operandi": ["l4", "l5"], "risultato": 100,
                                        "descrizione": "somma delle due quote lette: aritmetica sui valori indicati"}]
        self.assertRejected(s, "grandezze non omogenee")
        s = base(); s["aritmetica"] = [{"id": "a1", "operazione": "differenza", "operandi": ["l3", "l2"], "risultato": 450000,
                                        "descrizione": "differenza fra importo massimo e minimo letti: aritmetica sui valori indicati"}]
        self.assertValid(s)

    def test_no_loan_calculations_or_approval(self):
        for text in ("simulazione del piano di rimborso", "interessi complessivi sul prestito", "rata stimata",
                     "risparmio rispetto a un prestito ordinario", "prestito approvato", "la banca concederà la quota",
                     "più conveniente del prestito bancario"):
            s = base(); cond(s, "l10")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["piano_di_ammortamento"] = []
        self.assertRejected(s, "campo di conclusione")
        s = base(); cond(s, "l10")["note"] = "letto nel testo incollato; l'istruttoria spetta al gestore e alla banca"
        self.assertValid(s)

    def test_not_applicable_declared(self):
        s = base(); c = cond(s, "l14")
        c.update(status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2027-05-03 che non chiede la quota bancaria",
                 examined=False, source_ref=None, data_fonte=None, testo_letto=None, riferimento_fonte=None, fonti_ids=[], valore=None)
        self.assertValid(s)
        c["note"] = "quota bancaria non necessaria"
        self.assertRejected(s, "NON_APPLICABILE solo per un'assenza dichiarata")

    def test_conflict_rate(self):
        s = base(); c = cond(s, "l6")
        c.update(status="CONFLITTO_FONTI", note="avviso e scheda tecnica riportano tassi diversi", examined=False,
                 source_ref=None, data_fonte=None, testo_letto=None, riferimento_fonte=None, valore=None, numero=None,
                 fonti=[{"source_ref": "avviso, punto 5.3", "examined": True, "data_fonte": "2027-04-10", "riportato": "0,50 per cento"},
                        {"source_ref": "scheda tecnica, punto 1", "examined": True, "data_fonte": "2027-04-20", "riportato": "0,75 per cento"}])
        partial(s, "tasso in conflitto fra avviso e scheda tecnica")
        s["questions"] = [{"id": "q1", "text": "Quale testo fa fede per il tasso agevolato?", "resolves": "l6"}]
        self.assertValid(s)
        c["numero"] = 0.5
        self.assertRejected(s, "numero senza valore")


if __name__ == "__main__":
    unittest.main()
