"""Regole proprie di business-investment-readiness: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vir", ROOT / "scripts" / "validate_investment_readiness.py")
vir = importlib.util.module_from_spec(spec); spec.loader.exec_module(vir)
EXAMPLE = json.loads((ROOT / "business-investment-readiness/references/example-investment-readiness.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-09-10"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano elementi da riscontrare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def el(s, iid):
    return next(x for x in s["elementi"] if x["id"] == iid)


UNCHECKED = dict(examined=False, source_ref=None, data_fonte=None, evidenza=None, documenti_ids=[])


class InvestmentReadiness(unittest.TestCase):
    def errs(self, s):
        return vir.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_present_needs_provided_document(self):
        s = base(); el(s, "e2").update(status="DICHIARATO", note=NOTE, **UNCHECKED)
        self.assertRejected(s, "riscontro presente con stato DICHIARATO")
        el(s, "e2")["riscontro"] = "da_confermare"
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "cap table dichiarata e non fornita")
        s["questions"] = [{"id": "q1", "text": "Può allegare la cap table?", "resolves": "e2"}]
        self.assertValid(s)
        s = base(); el(s, "e2")["evidenza"] = None
        self.assertRejected(s, "evidenza dice che cosa si vede")

    def test_declared_absence_closes_item(self):
        s = base(); self.assertEqual(el(s, "e4")["status"], "DICHIARATO")
        self.assertValid(s)
        el(s, "e4")["evidenza"] = "nessun business plan"
        self.assertRejected(s, "evidenza null")

    def test_proposed_item_open_and_not_in_blocked_sheet(self):
        s = base()
        s["elementi"].append({"id": "e6", "area": "proprieta_intellettuale", "descrizione": "titolarità dei marchi registrati",
                              "origine": "proposto_dalla_skill", "riscontro": None, "evidenza": None, "testo_letto": None,
                              "riferimento_fonte": None, "fonti_ids": [], "documenti_ids": [], "status": "PROPOSTA", "note": None,
                              "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "elemento proposto non ancora riscontrato")
        self.assertValid(s)
        s["operazione"].update(value=None, status="MANCANTE", note=None)
        s["elementi"] = [el(s, "e5")]
        s["outcome"] = "BLOCCATO_DA_DATI"
        s["questions"] = [{"id": "q1", "text": "Per quale raccolta deve preparare l'elenco la scheda?", "resolves": "operazione"}]
        self.assertRejected(s, "voce proposta dalla skill in una scheda bloccata")

    def test_read_in_request_needs_pasted_request(self):
        s = base(); el(s, "e1")["fonti_ids"] = []
        self.assertRejected(s, "origine letto_in_richiesta")
        s = base(); el(s, "e5")["testo_letto"] = "Pitch deck"
        self.assertRejected(s, "solo per una voce letta nella richiesta")

    def test_closed_lists(self):
        s = base(); el(s, "e1")["area"] = "punti_di_forza"
        self.assertRejected(s, "area 'punti_di_forza' non ammessa")
        s = base(); el(s, "e1")["riscontro"] = "ottimo"
        self.assertRejected(s, "riscontro 'ottimo' non ammesso")
        s = base(); el(s, "e1")["origine"] = "consigliato"
        self.assertRejected(s, "origine 'consigliato' non ammessa")

    def test_no_score_or_investability(self):
        for text in ("startup investibile", "pronta per gli investitori", "livello di preparazione", "cap table ottima",
                     "gli investitori chiederanno il bilancio", "valutazione implicita della società", "abbiamo inviato la data room"):
            s = base(); el(s, "e2")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["readiness_score"] = 7
        self.assertRejected(s, "campo di conclusione")
        s = base(); el(s, "e2")["note"] = "riscontrata nel documento fornito; l'invio agli investitori resta all'impresa"
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
