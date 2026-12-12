"""Regole proprie di business-investment-due-diligence: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vdd", ROOT / "scripts" / "validate_investment_due_diligence.py")
vdd = importlib.util.module_from_spec(spec); spec.loader.exec_module(vdd)
EXAMPLE = json.loads((ROOT / "business-investment-due-diligence/references/example-investment-due-diligence.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-07-12"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano controlli da riscontrare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def ctl(s, iid):
    return next(x for x in s["controlli"] if x["id"] == iid)


class InvestmentDueDiligence(unittest.TestCase):
    def errs(self, s):
        return vdd.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_perspective_closed_list(self):
        s = base(); s["prospettiva"]["value"] = "consulente"
        self.assertRejected(s, "value 'consulente' non ammesso")
        s = base(); s["prospettiva"].update(value=None, status="MANCANTE", note=None)
        partial(s, "prospettiva non indicata")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")

    def test_absence_of_evidence_needs_examined_document(self):
        s = base(); ctl(s, "c5")["documenti_ids"] = []
        self.assertRejected(s, "documento fornito ed esaminato")
        s = base(); ctl(s, "c5")["evidenza"] = None
        self.assertRejected(s, "evidenza dice che cosa si vede")

    def test_discrepancy_between_documents(self):
        s = base(); c = ctl(s, "c3")
        c.update(riscontro="difforme", status="CONFLITTO_FONTI", note="pitch e bilancio riportano ricavi diversi", examined=False,
                 source_ref=None, data_fonte=None, evidenza=None,
                 fonti=[{"source_ref": "presentazione, pagina 7", "examined": True, "data_fonte": "2027-05-20", "riportato": "ricavi 2026: 1,2 milioni di euro"},
                        {"source_ref": "bilancio 2026, pagina 4", "examined": True, "data_fonte": "2027-04-26", "riportato": "ricavi delle vendite 2026: 980.000 euro"}])
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "ricavi difformi fra presentazione e bilancio")
        s["questions"] = [{"id": "q1", "text": "Quale documento riporta i ricavi definitivi del 2026?", "resolves": "c3"}]
        self.assertValid(s)
        c["evidenza"] = "differenza fra pitch e bilancio"
        self.assertRejected(s, "evidenza null")
        c.update(status="DA_CONFERMARE", fonti=[], evidenza=None, note="ricavi dichiarati in chat diversi dal bilancio")
        self.assertRejected(s, "riscontro difforme da confermare")

    def test_declared_claim_stays_open(self):
        s = base(); ctl(s, "c4").update(riscontro="dichiarato", status="DICHIARATO", note=NOTE, examined=False, source_ref=None,
                                         data_fonte=None, evidenza=None, documenti_ids=[])
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "contratti dichiarati e non forniti")
        s["questions"] = [{"id": "q1", "text": "Può allegare i contratti con i clienti principali?", "resolves": "c4"}]
        self.assertValid(s)
        ctl(s, "c4")["status"] = "VERIFICATO"
        self.assertRejected(s, "riscontro dichiarato con stato VERIFICATO")

    def test_closed_lists(self):
        s = base(); ctl(s, "c1")["riscontro"] = "criticita_grave"
        self.assertRejected(s, "riscontro 'criticita_grave' non ammesso")
        s = base(); ctl(s, "c1")["area"] = "red_flags"
        self.assertRejected(s, "area 'red_flags' non ammessa")

    def test_no_conclusion_on_risk_value_or_suitability(self):
        for text in ("red flag sul marchio", "criticità grave", "rischio alto", "l'investimento è sicuro", "si può procedere",
                     "la clausola è vessatoria", "valutazione corretta della società", "nessuna criticità", "punti critici"):
            s = base(); ctl(s, "c5")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); ctl(s, "c5")["severita"] = "alta"
        self.assertRejected(s, "campo di conclusione")
        s = base(); ctl(s, "c5")["note"] = "esaminati i documenti forniti: il certificato non vi si trova"
        self.assertValid(s)

    def test_no_proposed_controls_when_blocked(self):
        s = base(); s["operazione"].update(value=None, status="MANCANTE", note=None)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "operazione non indicata dall'utente"
        s["questions"] = [{"id": "q1", "text": "Quale operazione deve coprire la lista di controllo?", "resolves": "operazione"}]
        s["controlli"] = [ctl(base(), "c5")]
        self.assertRejected(s, "voce proposta dalla skill in una scheda bloccata")
        s["controlli"] = [ctl(base(), "c1")]
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
