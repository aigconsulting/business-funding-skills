"""Regole proprie di business-grants: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vgr", ROOT / "scripts" / "validate_grants.py")
vgr = importlib.util.module_from_spec(spec); spec.loader.exec_module(vgr)
EXAMPLE = json.loads((ROOT / "business-grants/references/example-grants.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-03-02"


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
                 riferimento_fonte=None, note="testo scaricato dall'utente e non incollato")
    s["condizioni"], s["aritmetica"] = [], []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'avviso non incollato: condizioni non leggibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
    return s


class Grants(unittest.TestCase):
    def errs(self, s):
        return vgr.validate(s)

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
        s = no_avviso(base()); s["questions"] = [{"id": "q1", "text": "Può incollare il manuale di rendicontazione?", "resolves": "f2"}]
        self.assertRejected(s, "una domanda che ne chieda il testo")

    def test_blocked_sheet_keeps_declared_conditions_no_arithmetic(self):
        s = no_avviso(base())
        s["condizioni"] = [declared(cond(base(), "c9"), valore=None, numero=None, unita=None)]
        self.assertValid(s)
        s["condizioni"][0].update(status="MANCANTE", note=None)
        self.assertRejected(s, "stato MANCANTE non ammesso")
        s = no_avviso(base())
        s["condizioni"] = [declared(cond(base(), "c3"), valore="metà delle spese, ci ha detto la Regione", numero=None)]
        s["aritmetica"] = copy.deepcopy(base()["aritmetica"])
        self.assertRejected(s, "nessuna operazione in una scheda bloccata")

    def test_declared_condition_keeps_partial(self):
        s = base(); declared(cond(s, "c8"), valore=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "regola sul cumulo riferita dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare il punto dell'avviso sul cumulo?", "resolves": "c8"}]
        self.assertValid(s)

    def test_read_condition_needs_text_and_point(self):
        s = base(); cond(s, "c5")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); declared(cond(s, "c5")); cond(s, "c5")["testo_letto"] = "testo"
        self.assertRejected(s, "solo per una voce letta")

    def test_value_as_written_never_computed(self):
        s = base(); cond(s, "c12")["valore"] = "fino al 2031"
        self.assertRejected(s, "non compaiono nel testo letto")
        s = base(); cond(s, "c2")["numero"] = 20000
        self.assertRejected(s, "non compare nel valore scritto")

    def test_distinct_amount_items(self):
        s = base(); cond(s, "c3")["unita"] = "euro"
        self.assertRejected(s, "voci distinte")
        s = base(); cond(s, "c2")["unita"] = "percentuale"
        self.assertRejected(s, "voci distinte")
        s = base(); cond(s, "c2")["voce"] = "contributo_spettante"
        self.assertRejected(s, "voce 'contributo_spettante' non ammessa")

    def test_arithmetic_only_as_such(self):
        s = base(); s["aritmetica"][0]["descrizione"] = "contributo della misura per l'impresa"
        self.assertRejected(s, "aritmetica sui valori indicati")
        s = base(); s["aritmetica"][0]["risultato"] = 12000
        self.assertRejected(s, "diverso dall'aritmetica")
        s = base(); s["aritmetica"][0].update(operazione="somma", operandi=["c1", "c2"], risultato=3040000)
        self.assertRejected(s, "grandezze non omogenee")
        s = base(); declared(cond(s, "c4"), valore="circa 25.000 euro", numero=25000)
        s["aritmetica"][0]["risultato"] = 12500
        partial(s, "soglia di spesa dichiarata dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare il punto dell'avviso sulla soglia di spesa?", "resolves": "c4"}]
        self.assertValid(s)

    def test_no_acquired_or_due_grant(self):
        for text in ("contributo acquisito", "il contributo è già ottenuto", "avete diritto al contributo",
                     "contributo spettante all'impresa", "sarete finanziati", "il saldo verrà erogato"):
            s = base(); cond(s, "c10")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["contributo_spettante"] = 10000
        self.assertRejected(s, "campo di conclusione")
        s = base(); cond(s, "c10")["note"] = "letto nel testo incollato; l'erogazione dipende dalla verifica dell'ente"
        self.assertValid(s)

    def test_conflict_between_notice_and_amendment(self):
        s = base(); c = cond(s, "c3")
        c.update(status="CONFLITTO_FONTI", note="avviso e rettifica riportano intensità diverse", examined=False,
                 source_ref=None, data_fonte=None, testo_letto=None, riferimento_fonte=None, valore=None, numero=None,
                 fonti=[{"source_ref": "avviso, punto 5.1", "examined": True, "data_fonte": "2027-02-15", "riportato": "50 per cento"},
                        {"source_ref": "rettifica, punto 1", "examined": True, "data_fonte": "2027-02-28", "riportato": "40 per cento"}])
        s["aritmetica"] = []
        partial(s, "intensità in conflitto fra avviso e rettifica")
        s["questions"] = [{"id": "q1", "text": "Quale testo fa fede per l'intensità?", "resolves": "c3"}]
        self.assertValid(s)
        c["valore"] = "50 per cento"
        self.assertRejected(s, "valore null")


if __name__ == "__main__":
    unittest.main()
