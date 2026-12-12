"""Regole proprie di business-post-submission-tracker: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vpt", ROOT / "scripts" / "validate_post_submission_tracker.py")
vpt = importlib.util.module_from_spec(spec); spec.loader.exec_module(vpt)
EXAMPLE = json.loads((ROOT / "business-post-submission-tracker/references/example-post-submission-tracker.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-07-05"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano eventi da documentare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def item(s, coll, iid):
    return next(x for x in s[coll] if x["id"] == iid)


def declared(it, **kw):
    it.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
              riferimento_fonte=None, fonti_ids=[], documenti_ids=[], **kw)
    return it


class PostSubmissionTracker(unittest.TestCase):
    def errs(self, s):
        return vpt.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_declared_event_allowed_never_verified_from_chat(self):
        s = base(); declared(item(s, "eventi", "e4"))
        self.assertValid(s)
        s = base(); e = declared(item(s, "eventi", "e4")); e["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); declared(item(s, "eventi", "e4"))
        item(s, "eventi", "e4")["note"] = "riferito dall'utente: l'ente al telefono ci ha detto che siamo in graduatoria (messaggio del 2027-07-05)"
        self.assertValid(s)

    def test_event_date_as_written_never_computed(self):
        s = base(); item(s, "eventi", "e2")["data"] = "20 maggio 2027"
        self.assertRejected(s, "mai una data o un termine calcolato")
        s = base(); item(s, "eventi", "e1")["data"] = "25/03/2027"
        self.assertValid(s)

    def test_event_without_date_stays_open(self):
        s = base(); declared(item(s, "eventi", "e4"), data=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "graduatoria dichiarata senza data")
        s["questions"] = [{"id": "q1", "text": "In quale data è stata pubblicata la graduatoria?", "resolves": "e4.data"}]
        self.assertValid(s)

    def test_verified_event_needs_date(self):
        s = base(); item(s, "eventi", "e1")["data"] = None
        self.assertRejected(s, "VERIFICATO richiede la data")

    def test_chronological_order(self):
        s = base(); s["eventi"][0], s["eventi"][1] = s["eventi"][1], s["eventi"][0]
        self.assertRejected(s, "ordine delle date")

    def test_event_never_missing(self):
        s = base(); e = item(s, "eventi", "e4")
        e.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
                 riferimento_fonte=None, fonti_ids=[], data=None)
        self.assertRejected(s, "stato MANCANTE non ammesso")

    def test_closed_type_list(self):
        s = base(); item(s, "eventi", "e4")["tipo_evento"] = "esito_atteso"
        self.assertRejected(s, "tipo_evento 'esito_atteso' non ammesso")

    def test_term_as_written_and_linked(self):
        s = base(); item(s, "termini", "t1")["value"] = "entro il 20 maggio 2027"
        self.assertRejected(s, "mai una data o un termine calcolato")
        s = base(); item(s, "termini", "t1")["evento_id"] = "e9"
        self.assertRejected(s, "evento_id 'e9'")
        s = base(); t = item(s, "termini", "t1")
        t.update(value=None, status="CONFLITTO_FONTI", note="due comunicazioni con termini diversi", examined=False, source_ref=None,
                 data_fonte=None, testo_letto=None, riferimento_fonte=None, documenti_ids=[],
                 fonti=[{"source_ref": "comunicazione dell'ente, punto 2", "examined": True, "data_fonte": "2027-05-10", "riportato": "entro 10 giorni"},
                        {"source_ref": "rettifica dell'ente, punto 1", "examined": True, "data_fonte": "2027-05-12", "riportato": "entro 15 giorni"}])
        partial(s, "termine in conflitto fra due comunicazioni")
        s["questions"] = [{"id": "q1", "text": "Quale delle due comunicazioni fa fede per il termine?", "resolves": "t1"}]
        self.assertValid(s)

    def test_no_forecast_no_sent_reply_no_funding_conclusion(self):
        for text in ("la graduatoria uscirà a breve", "di solito l'ente risponde entro l'estate", "vale il silenzio-assenso",
                     "abbiamo inviato la risposta all'ente", "siete finanziati", "il progetto sarà approvato"):
            s = base(); item(s, "eventi", "e4")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["eventi"][2]["bozza_risposta"] = "testo"
        self.assertRejected(s, "campo di conclusione")
        s = base(); item(s, "eventi", "e4")["note"] = "letto nella pagina incollata; nessuna conclusione sull'erogazione"
        self.assertValid(s)

    def test_empty_register_question(self):
        s = base(); s["eventi"], s["termini"] = [], []
        partial(s, "nessun evento dichiarato o letto")
        s["questions"] = [{"id": "q1", "text": "Quali comunicazioni avete ricevuto dall'ente dopo l'invio?", "resolves": "eventi"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"], s["questions"] = "COMPLETO", None, []
        self.assertRejected(s, "nessun evento dichiarato o letto")

    def test_source_not_applicable_declared(self):
        s = base(); f = s["fonti_da_consultare"][1]
        f.update(status="NON_APPLICABILE", examined=False, testo_incollato=False, source_ref=None, data_fonte=None, riferimento_fonte=None,
                 note="l'utente dichiara nel messaggio del 2027-07-05 che l'ente non pubblica graduatorie")
        item(s, "eventi", "e4")["fonti_ids"] = []
        s["eventi"] = s["eventi"][:3]
        self.assertValid(s)
        f["note"] = "non serve"
        self.assertRejected(s, "NON_APPLICABILE solo per un'assenza dichiarata")


if __name__ == "__main__":
    unittest.main()
