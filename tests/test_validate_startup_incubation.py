"""Regole proprie di business-startup-incubation: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vsi", ROOT / "scripts" / "validate_startup_incubation.py")
vsi = importlib.util.module_from_spec(spec); spec.loader.exec_module(vsi)
EXAMPLE = json.loads((ROOT / "business-startup-incubation/references/example-startup-incubation.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-02-08"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano condizioni da leggere nel testo"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def item(s, coll, iid):
    return next(x for x in s[coll] if x["id"] == iid)


def declared(c, **kw):
    c.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, fonti_ids=[], documenti_ids=[], **kw)
    for k in ("testo_letto", "riferimento_fonte"):
        if k in c:
            c[k] = None
    return c


def no_text(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="regolamento consultato dall'utente sul sito, non incollato")
    declared(s["programmi"][0])
    s["condizioni"] = [declared(item(base(), "condizioni", "k3"), valore="una quota del 3 per cento, ci hanno detto")]
    return partial(s, "regolamento non incollato: condizioni solo dichiarate")


class StartupIncubation(unittest.TestCase):
    def errs(self, s):
        return vsi.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_no_programme_blocks(self):
        s = base(); s["programmi"], s["condizioni"] = [], []
        s["rinvii"] = [r for r in s["rinvii"] if r["skill"] != "business-venture-capital"]
        partial(s, "nessun programma indicato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s["outcome"] = "BLOCCATO_DA_DATI"
        s["questions"] = [{"id": "q1", "text": "Quale programma deve coprire la scheda?", "resolves": "programmi"}]
        self.assertValid(s)

    def test_regulation_not_pasted_partial_not_blocked(self):
        s = no_text(base())
        s["questions"] = [{"id": "q1", "text": "Può incollare il regolamento del programma?", "resolves": "f1"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_equity_requires_referral_to_venture_capital(self):
        s = base(); s["rinvii"] = [r for r in s["rinvii"] if r["skill"] != "business-venture-capital"]
        self.assertRejected(s, "rinvio per nome a business-venture-capital")
        item(s, "condizioni", "k3").update(status="NON_APPLICABILE", note="l'utente dichiara nel messaggio che il programma ha tolto l'equity",
                                           examined=False, source_ref=None, data_fonte=None, testo_letto=None,
                                           riferimento_fonte=None, fonti_ids=[], valore=None)
        self.assertValid(s)

    def test_programme_without_conditions_not_complete(self):
        s = base()
        s["programmi"].append(declared(dict(s["programmi"][0], id="p2", nome="incubatore di Camera di commercio (esempio)")))
        self.assertRejected(s, "programmi senza alcuna condizione")
        partial(s, "secondo programma senza condizioni")
        self.assertValid(s)

    def test_condition_belongs_to_programme(self):
        s = base(); item(s, "condizioni", "k1")["programma_id"] = "p9"
        self.assertRejected(s, "programma_id 'p9' non è l'id")
        s = base(); item(s, "condizioni", "k1")["voce"] = "valore_del_programma"
        self.assertRejected(s, "voce 'valore_del_programma' non ammessa")
        s = base(); s["programmi"][0]["tipo_programma"] = "programma_top"
        self.assertRejected(s, "tipo_programma 'programma_top' non ammesso")

    def test_value_as_written(self):
        s = base(); item(s, "condizioni", "k7")["valore"] = "fino al 30 aprile 2027"
        self.assertRejected(s, "non compaiono nel testo letto")

    def test_no_opportunity_judgement_or_selection_promise(self):
        for text in ("ne vale la pena", "il programma è interessante", "equity eccessiva", "fa al caso vostro",
                     "sarete selezionati", "candidatura pronta per l'invio", "abbiamo inviato la candidatura", "conviene"):
            s = base(); item(s, "condizioni", "k3")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["programmi"][0]["opportunita"] = "alta"
        self.assertRejected(s, "campo di conclusione")
        s = base(); item(s, "condizioni", "k3")["note"] = "letto nel regolamento incollato, come scritto"
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
