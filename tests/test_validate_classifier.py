"""Regole proprie di business-funding-classifier: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vcl", ROOT / "scripts" / "validate_classifier.py")
vcl = importlib.util.module_from_spec(spec); spec.loader.exec_module(vcl)
EXAMPLE = json.loads((ROOT / "business-funding-classifier/references/example-classifier.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="tipologia di un componente ancora da leggere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def comp(s, cid):
    return next(c for c in s["componenti"] if c["id"] == cid)


def missing_comp(c):
    c.update(tipologia=None, testo_letto=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    return c


def declared_comp(c, t):
    c.update(tipologia=t, testo_letto=None, status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, fonti=[])
    return c


class Classifier(unittest.TestCase):
    def errs(self, s):
        return vcl.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_closed_type_list(self):
        s = base(); comp(s, "c1")["tipologia"] = "fondo_perduto"
        self.assertRejected(s, "tipologia 'fondo_perduto' non ammessa")

    def test_type_only_declared_or_read(self):
        s = base(); missing_comp(comp(s, "c1")); partial(s)
        self.assertValid(s)
        comp(s, "c1")["tipologia"] = "contributo"
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = base(); declared_comp(comp(s, "c1"), "contributo")
        self.assertValid(s)
        comp(s, "c1")["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_read_words_only_from_examined_text(self):
        s = base(); c = declared_comp(comp(s, "c1"), "contributo")
        c["testo_letto"] = "L'agevolazione è concessa come contributo a fondo perduto."
        self.assertRejected(s, "testo_letto solo da un testo incollato ed esaminato")

    def test_other_needs_description(self):
        s = base(); c = declared_comp(comp(s, "c3"), "altro"); c["descrizione"] = "premio in denaro per il vincitore della selezione"
        self.assertValid(s)
        c["descrizione"] = None
        self.assertRejected(s, "'altro' richiede la descrizione")

    def test_no_type_decided_in_text(self):
        s = base(); comp(s, "c1")["descrizione"] = "dal nome, è un contributo a fondo perduto"
        self.assertRejected(s, "formula di conclusione")
        s = base(); comp(s, "c1")["note"] = "tipologia letta; di fatto funziona come una garanzia"
        self.assertRejected(s, "formula di conclusione")

    def test_regime_only_declared_or_read(self):
        s = base(); s["regime_indicato"]["note"] = "regime letto; lo strumento rientra nel de minimis"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["misura"]["note"] = "titolo letto; è un aiuto di Stato"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["componenti"][0]["regime_applicabile"] = "de minimis"
        self.assertRejected(s, "campo di conclusione")

    def test_regime_not_applicable_only_declared(self):
        s = base(); s["regime_indicato"].update(value=None, status="NON_APPLICABILE", examined=False, source_ref=None, data_fonte=None,
                                                note="l'utente dichiara nel messaggio che lo strumento è privato")
        self.assertValid(s)
        s["regime_indicato"]["note"] = "strumento privato"
        self.assertRejected(s, "assenza dichiarata dall'utente")
        s = base(); s["misura"].update(value=None, status="NON_APPLICABILE", examined=False, source_ref=None, data_fonte=None,
                                       note="dichiarato dall'utente")
        self.assertRejected(s, "stato NON_APPLICABILE non ammesso")

    def test_operational_sheet_needs_a_component(self):
        s = partial(base()); s["componenti"] = []
        self.assertRejected(s, "almeno un componente")

    def test_minimal_component_from_unnamed_instrument(self):
        s = base()
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                     riferimento_fonte=None, note="testo non incollato")
        for k in ("misura", "ente_erogatore"):
            s[k].update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None)
        s["regime_indicato"].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
        c = missing_comp(comp(s, "c1")); c["descrizione"] = "lo strumento della Camera di commercio, con le parole dell'utente"
        s["componenti"] = [c]
        partial(s, "tipologia non detta né letta")
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
        self.assertValid(s)

    def test_blocked_sheet_opens_no_components(self):
        s = base(); s["ente_erogatore"].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "ente erogatore non indicato"
        s["questions"] = [{"id": "q1", "text": "Chi eroga o gestisce lo strumento?", "resolves": "ente_erogatore"}]
        self.assertValid(s)
        missing_comp(comp(s, "c1"))
        self.assertRejected(s, "voce MANCANTE in una scheda bloccata")

    def test_type_conflict_between_texts(self):
        s = base(); c = comp(s, "c1")
        c.update(tipologia=None, testo_letto=None, status="CONFLITTO_FONTI", note="avviso e pagina descrivono forme diverse",
                 examined=False, source_ref=None, data_fonte=None,
                 fonti=[{"source_ref": "avviso, punto 4", "examined": True, "data_fonte": "2026-10-30", "riportato": "contributo a fondo perduto"},
                        {"source_ref": "pagina dell'Agenzia, sezione 2", "examined": True, "data_fonte": "2026-12-03", "riportato": "finanziamento agevolato"}])
        partial(s, "tipologia in conflitto fra avviso e pagina")
        s["questions"] = [{"id": "q1", "text": "Quale dei due testi fa fede per la forma dell'agevolazione?", "resolves": "c1"}]
        self.assertValid(s)
        s["questions"][0]["text"] = "È un contributo?"
        self.assertRejected(s, "formula di conclusione")


if __name__ == "__main__":
    unittest.main()
