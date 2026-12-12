"""Regole proprie di business-closure-obligations: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vco", ROOT / "scripts" / "validate_closure_obligations.py")
vco = importlib.util.module_from_spec(spec); spec.loader.exec_module(vco)
EXAMPLE = json.loads((ROOT / "business-closure-obligations/references/example-closure-obligations.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2029-06-25"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano obblighi da leggere nel testo"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def ob(s, iid):
    return next(x for x in s["obblighi"] if x["id"] == iid)


def declared(o, **kw):
    o.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
             riferimento_fonte=None, periodo=None, fonti_ids=[], documenti_ids=[], **kw)
    return o


class ClosureObligations(unittest.TestCase):
    def errs(self, s):
        return vco.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_declared_obligation_open_without_period(self):
        s = base(); declared(ob(s, "o1"))
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "obbligo di mantenimento riferito dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'articolo sul mantenimento dei beni?", "resolves": "o1"}]
        self.assertValid(s)
        ob(s, "o1")["periodo"] = "tre anni"
        self.assertRejected(s, "periodo solo come letto")

    def test_period_as_written_never_computed(self):
        s = base(); ob(s, "o1")["periodo"] = "fino al 15 giugno 2032"
        self.assertRejected(s, "mai una data o un termine calcolato")
        s = base(); ob(s, "o1")["note"] = "il vincolo cessa il 15 giugno 2032"
        self.assertRejected(s, "data di fine di un obbligo ricavata")
        s = base(); ob(s, "o1")["note"] = "letto nel decreto; il periodo decorre come scritto nel testo"
        self.assertValid(s)

    def test_closure_event_required_for_complete(self):
        s = base(); s["evento_di_chiusura"].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "evento di chiusura non indicato")
        s["questions"] = [{"id": "q1", "text": "Quale documento attesta la liquidazione del saldo?", "resolves": "evento_di_chiusura"}]
        self.assertValid(s)

    def test_read_obligation_needs_text_and_point(self):
        s = base(); ob(s, "o2")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")

    def test_closed_type_list(self):
        s = base(); ob(s, "o2")["tipo_obbligo"] = "rischio_revoca"
        self.assertRejected(s, "tipo_obbligo 'rischio_revoca' non ammesso")

    def test_no_text_keeps_partial(self):
        s = base()
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                     riferimento_fonte=None, note="testo non incollato dall'utente")
        s["obblighi"] = [declared(ob(base(), "o1"))]
        partial(s, "testi degli obblighi non incollati")
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo del decreto di concessione?", "resolves": "f2"}]
        self.assertValid(s)
        s["obblighi"][0].update(status="MANCANTE", note=None)
        self.assertRejected(s, "stato MANCANTE non ammesso")  # la skill non apre obblighi
        s["obblighi"][0].update(status="DICHIARATO", note=NOTE)
        s["outcome"], s["outcome_reason"], s["questions"] = "COMPLETO", None, []
        self.assertRejected(s, "nessun testo incollato")

    def test_text_read_needs_obligations(self):
        s = base(); s["obblighi"] = []
        self.assertRejected(s, "almeno un obbligo letto")

    def test_conflict_on_period(self):
        s = base(); o = ob(s, "o4")
        o.update(status="CONFLITTO_FONTI", note="avviso e disciplinare riportano periodi diversi", examined=False, source_ref=None,
                 data_fonte=None, testo_letto=None, riferimento_fonte=None, periodo=None,
                 fonti=[{"source_ref": "avviso, punto 10.3", "examined": True, "data_fonte": "2026-11-14", "riportato": "per 5 anni"},
                        {"source_ref": "disciplinare, punto 4.1", "examined": True, "data_fonte": "2027-07-20", "riportato": "per 10 anni"}])
        partial(s, "periodo di conservazione in conflitto")
        s["questions"] = [{"id": "q1", "text": "Quale dei due testi fa fede per la conservazione?", "resolves": "o4"}]
        self.assertValid(s)

    def test_no_risk_estimate(self):
        for text in ("rischio di revoca basso", "non rischiate nulla", "la revoca è esclusa", "siete al sicuro",
                     "probabilmente non ci saranno controlli"):
            s = base(); ob(s, "o5")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); ob(s, "o5")["rischio_revoca"] = "basso"
        self.assertRejected(s, "campo di conclusione")
        s = base(); ob(s, "o5")["note"] = "letto nell'avviso; la skill non stima l'esito dei controlli"
        self.assertValid(s)

    def test_refusal_names_topic(self):
        s = partial(base(), "richiesta di stima rifiutata")
        s["refused"] = [{"request": "rischiamo la revoca?", "reason": "la skill non fa la stima del rischio di revoca né il calcolo della data di fine"}]
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
