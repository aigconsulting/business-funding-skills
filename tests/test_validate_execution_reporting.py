"""Regole proprie di business-execution-reporting: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ver", ROOT / "scripts" / "validate_execution_reporting.py")
ver = importlib.util.module_from_spec(spec); spec.loader.exec_module(ver)
EXAMPLE = json.loads((ROOT / "business-execution-reporting/references/example-execution-reporting.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2028-03-15"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano spese da documentare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def item(s, coll, iid):
    return next(x for x in s[coll] if x["id"] == iid)


def declared(it, **kw):
    it.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
              riferimento_fonte=None, fonti_ids=[], documenti_ids=[], **kw)
    return it


class ExecutionReporting(unittest.TestCase):
    def errs(self, s):
        return ver.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_rules_only_read(self):
        s = base(); declared(item(s, "regole", "r2"))
        self.assertRejected(s, "stato DICHIARATO non ammesso")
        s = base(); item(s, "regole", "r2")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")

    def test_avviso_read_needs_rules(self):
        s = base(); s["regole"] = []
        self.assertRejected(s, "almeno una regola letta")

    def test_no_pasted_text_keeps_partial(self):
        s = base(); s["regole"] = []
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                     riferimento_fonte=None, note="testo non incollato dall'utente")
        declared(item(s, "spese", "s1"))
        partial(s, "testi delle regole non incollati")
        s["questions"] = [{"id": "q1", "text": "Può incollare la parte dell'avviso sulle spese?", "resolves": "f1"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"], s["questions"] = "COMPLETO", None, []
        self.assertRejected(s, "nessun testo incollato")

    def test_declared_expense_allowed_number_as_written(self):
        s = base(); declared(item(s, "spese", "s4"))
        self.assertValid(s)
        item(s, "spese", "s4")["numero"] = 179000
        self.assertRejected(s, "non compare nel valore scritto")
        s = base(); declared(item(s, "spese", "s4"), importo="circa 180 mila euro", numero=None)
        s["aritmetica"] = [a for a in s["aritmetica"] if "s4" not in a["operandi"]]
        self.assertValid(s)

    def test_read_amount_backed_by_text(self):
        s = base(); item(s, "spese", "s2").update(importo="150.000,00 euro", numero=150000)
        self.assertRejected(s, "mai una data o un termine calcolato")

    def test_recognised_only_from_ente(self):
        s = base(); item(s, "spese", "s4")["fase"] = "riconosciuta_dall_ente"
        s["aritmetica"] = [a for a in s["aritmetica"] if "s4" not in a["operandi"]]
        self.assertRejected(s, "la skill non riconosce spese")
        s["documenti"].append({"id": "d5", "categoria": "comunicazione_ente", "descrizione": "nota dell'ente sulle spese riconosciute",
                               "fornito": True, "status": "VERIFICATO", "note": "fornita ed esaminata", "examined": True,
                               "source_ref": "nota dell'ente inviata il 2028-06-10 (esempio)", "data_fonte": "2028-06-10", "fonti": []})
        item(s, "spese", "s4").update(documenti_ids=["d5"], testo_letto="Spesa riconosciuta: 180.000,00 euro.",
                                      source_ref="nota dell'ente inviata il 2028-06-10 (esempio)", data_fonte="2028-06-10",
                                      riferimento_fonte="nota dell'ente, tabella 1 (esempio)")
        self.assertValid(s)

    def test_arithmetic_recomputed_and_homogeneous(self):
        s = base(); s["aritmetica"][0]["risultato"] = 210000
        self.assertRejected(s, "diverso dall'aritmetica")
        s = base(); s["aritmetica"][0]["operandi"] = ["s2", "s4"]
        self.assertRejected(s, "grandezze non omogenee")
        s = base(); s["aritmetica"][2]["operandi"] = ["s1", "x9"]
        self.assertRejected(s, "nessuna costante")

    def test_closed_lists(self):
        s = base(); item(s, "spese", "s2")["fase"] = "ammissibile"
        self.assertRejected(s, "fase 'ammissibile' non ammessa")
        s = base(); item(s, "regole", "r1")["tema"] = "massimali"
        self.assertRejected(s, "tema 'massimali' non ammesso")

    def test_no_eligibility_decision_or_balance_forecast(self):
        for text in ("spesa ammissibile secondo il punto letto", "fattura rendicontabile", "saldo previsto a giugno",
                     "il saldo sarà erogato a breve", "abbiamo trasmesso il rendiconto"):
            s = base(); item(s, "spese", "s2")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); item(s, "spese", "s2")["rendicontabile"] = True
        self.assertRejected(s, "campo di conclusione")
        s = base(); item(s, "spese", "s2")["note"] = "letto nella fattura fornita; la skill non la valuta"
        self.assertValid(s)

    def test_neutral_question_quotes_text_word(self):
        s = partial(base(), "regola da confermare")
        r = item(s, "regole", "r1"); r.update(status="DA_CONFERMARE", note="testo incollato solo in parte")
        s["questions"] = [{"id": "q1", "text": "Quale punto dell'avviso elenca le spese ammissibili?", "resolves": "r1"}]
        self.assertValid(s)

    def test_empty_register(self):
        s = base(); s["spese"], s["avanzamento"], s["aritmetica"] = [], [], []
        partial(s, "registro di avanzamento e spese ancora vuoto")
        s["questions"] = [{"id": "q1", "text": "Quali fatture avete ricevuto per il progetto?", "resolves": "spese"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"], s["questions"] = "COMPLETO", None, []
        self.assertRejected(s, "registro di avanzamento e spese vuoto")


if __name__ == "__main__":
    unittest.main()
