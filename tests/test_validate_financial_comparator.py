"""Regole proprie di business-funding-financial-comparator: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vfc", ROOT / "scripts" / "validate_financial_comparator.py")
vfc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vfc)
EXAMPLE = json.loads((ROOT / "business-funding-financial-comparator/references/example-financial-comparator.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="alcuni valori sono ancora da leggere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def val(s, vid):
    return next(v for st in s["strumenti"] for v in st["valori"] if v["id"] == vid)


def ari(s, aid):
    return next(a for a in s["aritmetica"] if a["id"] == aid)


def propose_all(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo non incollato")
    return s


class Comparator(unittest.TestCase):
    def errs(self, s):
        return vfc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_empty_register_blocks(self):
        s = propose_all(base()); s["strumenti"] = []; s["aritmetica"] = []; s["documenti"] = []; s["rinvii"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuno strumento indicato dall'utente"
        s["questions"] = [{"id": "q1", "text": "Quali strumenti deve confrontare la scheda?", "resolves": "strumenti"}]
        self.assertValid(s)
        partial(s, "nessuno strumento indicato dall'utente")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")

    def test_complete_needs_two_instruments(self):
        s = base(); s["strumenti"] = s["strumenti"][:1]; s["aritmetica"] = [ari(s, "a1")]
        self.assertRejected(s, "meno di due strumenti")
        partial(s, "un solo strumento indicato")
        s["documenti"] = []
        self.assertValid(s)

    def test_closed_lists(self):
        s = base(); val(s, "v2")["voce"] = "convenienza_relativa"
        self.assertRejected(s, "voce 'convenienza_relativa' non ammessa")
        s = base(); val(s, "v2")["unita"] = "punti"
        self.assertRejected(s, "unita 'punti' non ammessa")
        s = base(); s["strumenti"][0]["tipologia"]["value"] = "fondo_perduto"
        self.assertRejected(s, "value 'fondo_perduto' non ammesso")

    def test_number_must_appear_in_written_value(self):
        s = base(); val(s, "v6")["numero"] = 0.8
        self.assertValid(s)
        val(s, "v6")["numero"] = 1.2
        self.assertRejected(s, "non compare nel valore scritto")
        s = base(); val(s, "v1")["numero"] = 200000
        self.assertValid(s)

    def test_values_only_declared_or_read(self):
        s = base(); v = val(s, "v6")
        v.update(status="DICHIARATO", note="riferito dall'utente: la banca ci ha detto al telefono il tasso (messaggio del 2026-12-11)",
                 examined=False, source_ref=None, data_fonte=None)
        self.assertValid(s)
        v.update(status="VERIFICATO", examined=True, source_ref="la banca ci ha detto al telefono", data_fonte="2026-12-04")
        self.assertRejected(s, "dichiarazione di un terzo")

    def test_missing_value_is_null_not_zero(self):
        s = base(); v = val(s, "v8")
        v.update(valore=None, numero=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
        s["aritmetica"] = [ari(s, "a1")]
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Quale preammortamento indica la delibera?", "resolves": "v8"}]
        self.assertValid(s)
        v["valore"] = "0 mesi"
        self.assertRejected(s, "MANCANTE richiede dato null")

    def test_arithmetic_recomputed(self):
        s = base(); ari(s, "a1")["risultato"] = 100000
        self.assertRejected(s, "diverso dall'aritmetica")
        s = base(); ari(s, "a2")["risultato"] = 60.0
        self.assertValid(s)

    def test_arithmetic_only_on_declared_or_read_values(self):
        s = base(); ari(s, "a1")["operandi"] = ["v1", "costante"]
        self.assertRejected(s, "nessuna costante")
        s = base(); v = val(s, "v2")
        v.update(valore=None, numero=None, status="DA_CONFERMARE", note="percentuale illeggibile nel testo", examined=True)
        partial(s)
        self.assertRejected(s, "solo valori DICHIARATO o VERIFICATO")

    def test_arithmetic_units(self):
        s = base(); s["aritmetica"].append({"id": "a3", "operazione": "somma", "operandi": ["v1", "v7"], "risultato": 200072,
                                            "descrizione": "somma di valori indicati con unità diverse"})
        self.assertRejected(s, "stessa unità")
        s = base(); s["aritmetica"].append({"id": "a3", "operazione": "rapporto", "operandi": ["v3", "v1"], "risultato": 0.5,
                                            "descrizione": "rapporto fra l'importo massimo letto e la spesa indicata: aritmetica"})
        self.assertValid(s)

    def test_arithmetic_described_as_arithmetic_not_forecast(self):
        s = base(); ari(s, "a1")["descrizione"] = "contributo spettante all'impresa"
        self.assertRejected(s, "formula di conclusione")
        s = base(); ari(s, "a1")["descrizione"] = "previsione del contributo"
        self.assertRejected(s, "formula di conclusione")

    def test_no_convenience_or_recommendation(self):
        s = base(); s["strumenti"][1]["note"] = "nome letto nella delibera; è lo strumento più conveniente"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["strumenti"][0]["note"] = "titolo letto; il risparmio rispetto al prestito è evidente"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["miglior_strumento"] = "s1"
        self.assertRejected(s, "campo di conclusione")
        s = base(); val(s, "v6")["valore"] = "rata stimata di 2.900 euro al mese"
        self.assertRejected(s, "formula di conclusione")

    def test_amounts_only_in_values(self):
        s = base(); s["strumenti"][0]["note"] = "titolo letto; importo massimo 100.000 euro"
        self.assertRejected(s, "formula di conclusione")

    def test_value_conflict(self):
        s = base(); v = val(s, "v6")
        v.update(valore=None, numero=None, status="CONFLITTO_FONTI", note="offerta e delibera riportano tassi diversi", examined=False,
                 source_ref=None, data_fonte=None,
                 fonti=[{"source_ref": "offerta della banca, punto 2", "examined": True, "data_fonte": "2026-11-20", "riportato": "1,1% annuo"},
                        {"source_ref": "delibera della banca, punto 2", "examined": True, "data_fonte": "2026-12-04", "riportato": "0,8% annuo"}])
        partial(s, "tasso in conflitto fra offerta e delibera")
        s["questions"] = [{"id": "q1", "text": "Quale dei due documenti fa fede per il tasso?", "resolves": "v6"}]
        self.assertValid(s)

    def test_blocked_sheet_no_arithmetic_no_opened_values(self):
        s = base(); s["fabbisogno"].update(value=None, status="MANCANTE", note=None)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "fabbisogno non indicato dall'utente"
        s["questions"] = [{"id": "q1", "text": "Che cosa volete finanziare?", "resolves": "fabbisogno"}]
        self.assertRejected(s, "nessuna operazione in una scheda bloccata")
        s["aritmetica"] = []
        self.assertValid(s)
        val(s, "v8").update(valore=None, numero=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
        self.assertRejected(s, "voce MANCANTE in una scheda bloccata")

    def test_instrument_needs_source_or_document(self):
        s = base(); s["strumenti"][1]["fonti_ids"] = []
        self.assertValid(s)
        s["strumenti"][1]["documenti_ids"] = []
        self.assertRejected(s, "almeno una fonte da consultare o un documento")


if __name__ == "__main__":
    unittest.main()
