"""Regole proprie di business-venture-capital: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vvc", ROOT / "scripts" / "validate_venture_capital.py")
vvc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vvc)
EXAMPLE = json.loads((ROOT / "business-venture-capital/references/example-venture-capital.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-06-20"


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


class VentureCapital(unittest.TestCase):
    def errs(self, s):
        return vvc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_no_investor_blocks(self):
        s = base(); s["investitori"], s["condizioni"], s["documenti"] = [], [], []
        partial(s, "nessun investitore indicato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s["outcome"] = "BLOCCATO_DA_DATI"
        s["questions"] = [{"id": "q1", "text": "Quale investitore deve coprire la scheda?", "resolves": "investitori"}]
        self.assertValid(s)
        s["investitori"] = [dict(item(base(), "investitori", "i2"), status="MANCANTE", note=None, nome=None)]
        self.assertRejected(s, "stato MANCANTE non ammesso")

    def test_declared_contact_closed_declared_clause_open(self):
        s = base(); declared(item(s, "investitori", "i1"), fase_del_contatto="incontro")
        s["condizioni"] = [c for c in s["condizioni"] if c["id"].startswith("m")]
        for c in s["condizioni"]:
            c["investitore_id"] = "i1"
        s["documenti"] = []
        self.assertValid(s)
        s = base(); declared(item(s, "condizioni", "t2"), valore="2,4 milioni, ci hanno detto a voce")
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "valutazione riferita dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare la clausola del term sheet sulla valutazione?", "resolves": "t2"}]
        self.assertValid(s)

    def test_phase_linked_to_document(self):
        s = base(); item(s, "investitori", "i2")["fase_del_contatto"] = "lettera_di_interesse"
        self.assertRejected(s, "l'interesse dell'investitore non è un impegno")
        s["documenti"].append({"id": "d2", "categoria": "lettera_di_interesse", "descrizione": "lettera della rete (esempio)",
                               "fornito": False, "status": "DICHIARATO", "note": NOTE, "examined": False, "source_ref": None,
                               "data_fonte": None, "fonti": []})
        item(s, "investitori", "i2")["documenti_ids"] = ["d2"]
        partial(s, "lettera di interesse citata e non fornita")
        s["questions"] = [{"id": "q1", "text": "Può incollare la lettera di interesse della rete?", "resolves": "d2"}]
        self.assertValid(s)
        item(s, "investitori", "i2")["fase_del_contatto"] = "impegno_firmato"
        self.assertRejected(s, "fase_del_contatto 'impegno_firmato' non ammesso")

    def test_condition_belongs_to_investor(self):
        s = base(); item(s, "condizioni", "t1")["investitore_id"] = "i9"
        self.assertRejected(s, "investitore_id 'i9' non è l'id")

    def test_value_as_written_never_computed(self):
        s = base(); item(s, "condizioni", "t3")["valore"] = "20 per cento, quindi valutazione post-money di 3.000.000 euro"
        self.assertRejected(s, "non compaiono nel testo letto")
        s = base(); item(s, "condizioni", "t2")["voce"] = "valutazione_calcolata"
        self.assertRejected(s, "voce 'valutazione_calcolata' non ammessa")

    def test_no_commitment_valuation_or_reading(self):
        for text in ("il fondo investirà nella società", "round chiuso", "valutazione implicita della società",
                     "diluizione pari a un quinto", "la clausola di liquidazione è sfavorevole", "in sostanza il fondo controlla il consiglio",
                     "condizioni in linea con il mandato del fondo", "il programma è interessante"):
            s = base(); item(s, "condizioni", "t4")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["investitori"][0]["impegno"] = True
        self.assertRejected(s, "campo di conclusione")
        s = base(); item(s, "condizioni", "t9")["note"] = "letto nel term sheet; il closing resta subordinato alle condizioni lette"
        self.assertValid(s)

    def test_not_applicable_declared(self):
        s = base(); c = item(s, "condizioni", "t7")
        c.update(status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2027-06-20 che il vesting è stato tolto nella nuova versione",
                 examined=False, source_ref=None, data_fonte=None, testo_letto=None, riferimento_fonte=None, documenti_ids=[], valore=None)
        self.assertValid(s)
        c["note"] = "vesting non previsto"
        self.assertRejected(s, "NON_APPLICABILE solo per un'assenza dichiarata")


if __name__ == "__main__":
    unittest.main()
