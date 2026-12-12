"""Regole proprie di business-award-contract-manager: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vac", ROOT / "scripts" / "validate_award_contract_manager.py")
vac = importlib.util.module_from_spec(spec); spec.loader.exec_module(vac)
EXAMPLE = json.loads((ROOT / "business-award-contract-manager/references/example-award-contract-manager.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-07-25"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano clausole da leggere nel testo"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def cl(s, iid):
    return next(x for x in s["clausole"] if x["id"] == iid)


def declared(c, **kw):
    c.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
             riferimento_fonte=None, fonti_ids=[], documenti_ids=[], **kw)
    return c


def no_atto(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo ricevuto dall'utente e non incollato")
    s["clausole"] = []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'atto non incollato: clausole non leggibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo del decreto di concessione?", "resolves": "f1"}]
    return s


class AwardContractManager(unittest.TestCase):
    def errs(self, s):
        return vac.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_without_pasted_act_blocked(self):
        s = no_atto(base())
        self.assertValid(s)
        partial(s, "testo dell'atto non incollato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s = no_atto(base()); s["questions"] = [{"id": "q1", "text": "Può incollare il disciplinare?", "resolves": "f2"}]
        self.assertRejected(s, "una domanda che ne chieda il testo")

    def test_declared_clause_kept_when_blocked_but_open(self):
        s = no_atto(base())
        s["clausole"] = [declared(cl(base(), "k2"), termine=None)]
        self.assertValid(s)
        s["clausole"][0].update(status="MANCANTE", note=None)
        self.assertRejected(s, "stato MANCANTE non ammesso")

    def test_declared_clause_keeps_partial(self):
        s = base(); declared(cl(s, "k2"), termine=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "clausola sulla garanzia riferita dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo della clausola sulla garanzia?", "resolves": "k2"}]
        self.assertValid(s)

    def test_read_clause_needs_text_and_point(self):
        s = base(); cl(s, "k1")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); declared(cl(s, "k1")); cl(s, "k1")["testo_letto"] = "testo"
        self.assertRejected(s, "solo per una voce letta")

    def test_term_as_written_never_computed(self):
        s = base(); cl(s, "k1")["termine"] = "entro il 19 agosto 2027"
        self.assertRejected(s, "mai una data o un termine calcolato")
        s = base(); cl(s, "k3")["termine"] = "entro 18 mesi dalla data del decreto"
        self.assertValid(s)

    def test_closed_type_list(self):
        s = base(); cl(s, "k7")["tipo_clausola"] = "clausola_vessatoria"
        self.assertRejected(s, "tipo_clausola 'clausola_vessatoria' non ammesso")

    def test_conflict_between_act_and_amendment(self):
        s = base(); c = cl(s, "k3")
        c.update(status="CONFLITTO_FONTI", note="decreto e decreto di modifica riportano termini diversi", examined=False,
                 source_ref=None, data_fonte=None, testo_letto=None, riferimento_fonte=None, termine=None,
                 fonti=[{"source_ref": "decreto, articolo 4", "examined": True, "data_fonte": "2027-07-20", "riportato": "entro 18 mesi"},
                        {"source_ref": "decreto di modifica, articolo 1", "examined": True, "data_fonte": "2027-09-05", "riportato": "entro 24 mesi"}])
        partial(s, "termine di conclusione in conflitto")
        s["questions"] = [{"id": "q1", "text": "Quale dei due decreti fa fede per la conclusione?", "resolves": "k3"}]
        self.assertValid(s)
        c["termine"] = "entro 18 mesi"
        self.assertRejected(s, "termine null")

    def test_not_applicable_declared(self):
        s = base(); c = cl(s, "k2")
        c.update(status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2027-07-25 che non chiede l'anticipo",
                 examined=False, source_ref=None, data_fonte=None, testo_letto=None, riferimento_fonte=None, fonti_ids=[])
        self.assertValid(s)
        c["note"] = "anticipo non richiesto"
        self.assertRejected(s, "NON_APPLICABILE solo per un'assenza dichiarata")

    def test_no_legal_reading_signature_or_acceptance(self):
        for text in ("in sostanza la banca può revocare", "la clausola è vessatoria", "condizione sfavorevole all'impresa",
                     "potete firmare l'accettazione", "abbiamo firmato l'accettazione", "l'atto è efficace"):
            s = base(); cl(s, "k7")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); cl(s, "k1")["interpretazione"] = "x"
        self.assertRejected(s, "campo di conclusione")
        s = base(); cl(s, "k1")["note"] = "letto nell'articolo indicato; firma e accettazione restano all'impresa"
        self.assertValid(s)

    def test_act_read_needs_clauses(self):
        s = base(); s["clausole"] = []
        self.assertRejected(s, "almeno una clausola letta")


if __name__ == "__main__":
    unittest.main()
