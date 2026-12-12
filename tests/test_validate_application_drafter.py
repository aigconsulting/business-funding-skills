"""Regole proprie di business-application-drafter: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vad", ROOT / "scripts" / "validate_application_drafter.py")
vad = importlib.util.module_from_spec(spec); spec.loader.exec_module(vad)
EXAMPLE = json.loads((ROOT / "business-application-drafter/references/example-application-drafter.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano fatti da fornire"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def fatto(s, fid):
    return next(f for f in s["fatti"] if f["id"] == fid)


def frase(s, fid):
    return next(f for f in s["bozze"][0]["frasi"] if f["id"] == fid)


def missing(f):
    f.update(contenuto=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None,
             documenti_ids=[], fonti_ids=[])
    return f


class ApplicationDrafter(unittest.TestCase):
    def errs(self, s):
        return vad.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_fixed_marking(self):
        s = base(); s["bozze"][0]["marcatura"] = "versione finale"
        self.assertRejected(s, "marcatura obbligatoria e fissa")

    def test_every_sentence_linked_to_known_facts(self):
        s = base(); frase(s, "s4")["fatti_ids"] = []
        self.assertRejected(s, "indicare almeno un id")
        s = base(); frase(s, "s4")["fatti_ids"] = ["k9"]
        self.assertRejected(s, "'k9' non è l'id")
        s = partial(base()); missing(fatto(s, "k4"))
        s["questions"] = [{"id": "q1", "text": "Quale formazione è prevista per gli addetti?", "resolves": "k4"}]
        self.assertRejected(s, "una frase si regge solo su fatti DICHIARATO o VERIFICATO")
        s["bozze"][0]["frasi"] = [f for f in s["bozze"][0]["frasi"] if f["id"] != "s4"]
        self.assertValid(s)

    def test_numbers_only_from_linked_facts(self):
        s = base(); frase(s, "s3")["testo"] = "Il progetto comprende un impianto da 180.000 euro che riduce i consumi del 40%."
        self.assertRejected(s, "numeri non presenti nei fatti collegati (40)")
        s = base(); frase(s, "s3")["testo"] = "L'impianto costa 180.000 euro secondo il preventivo."
        self.assertValid(s)
        s = base(); frase(s, "s4")["testo"] = "Il progetto comprende la formazione di 12 addetti."
        self.assertRejected(s, "numeri non presenti")

    def test_commitments_only_if_declared(self):
        s = base(); frase(s, "s4")["testo"] = "L'impresa si impegna a formare gli addetti del reparto sul nuovo impianto."
        self.assertRejected(s, "impegno, obbligo o garanzia")
        fatto(s, "k4")["contenuto"] = "l'impresa si impegna a formare gli addetti del reparto sull'uso del nuovo impianto"
        self.assertValid(s)

    def test_no_promise_or_sending(self):
        s = base(); frase(s, "s5")["testo"] = "Il progetto sarà finanziato e ridurrà i consumi di gas del reparto a 250.000 Smc."
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["bozze"][0]["note"] = "la domanda è stata inviata sulla piattaforma"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["bozze"][0]["data_invio"] = "2026-12-12"
        self.assertRejected(s, "campo di conclusione")

    def test_project_words_allowed(self):
        s = base(); frase(s, "s4")["testo"] = "La formazione degli addetti sul nuovo impianto rende il processo più sostenibile."
        self.assertValid(s)

    def test_no_facts_no_draft(self):
        s = base(); s["fatti"] = []
        s["bozze"][0]["frasi"] = [{"id": "s1", "testo": "Officine Valtorta S.r.l. presenta il progetto.", "fatti_ids": ["soggetto"]}]
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessun fatto fornito su cui costruire la bozza"
        s["questions"] = [{"id": "q1", "text": "Quali contenuti volete inserire nella descrizione del progetto?", "resolves": "fatti"}]
        self.assertRejected(s, "nella scheda bloccata non si scrive alcuna bozza")
        s["bozze"] = []
        self.assertValid(s)

    def test_operational_sheet_has_a_draft(self):
        s = base(); s["bozze"] = []
        self.assertRejected(s, "almeno una bozza")

    def test_missing_fact_kept_open(self):
        s = base(); s["fatti"].append(missing({"id": "k6", "contenuto": "x", "fonti_ids": [], "documenti_ids": [], "status": "MANCANTE",
                                               "note": None, "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}))
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Qual è la data prevista per il collaudo?", "resolves": "k6"}]
        self.assertValid(s)

    def test_verified_fact_needs_pasted_text(self):
        s = base(); fatto(s, "k2")["documenti_ids"] = []
        self.assertRejected(s, "almeno un testo incollato ed esaminato")

    def test_section_read_needs_point(self):
        s = base(); s["bozze"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "sezione VERIFICATO richiede riferimento_fonte")
        s = base(); b = s["bozze"][0]
        b.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, fonti_ids=[])
        self.assertRejected(s, "riferimento_fonte solo per una sezione letta")
        b["riferimento_fonte"] = None
        self.assertValid(s)

    def test_reserved_fact_ids(self):
        s = base(); fatto(s, "k1")["id"] = "soggetto"
        frase(s, "s1")["fatti_ids"] = ["soggetto"]
        self.assertRejected(s, "riservato ai fatti di primo livello")


if __name__ == "__main__":
    unittest.main()
