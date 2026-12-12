"""Regole proprie di business-internationalization: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vin", ROOT / "scripts" / "validate_internationalization.py")
vin = importlib.util.module_from_spec(spec); spec.loader.exec_module(vin)
EXAMPLE = json.loads((ROOT / "business-internationalization/references/example-internationalization.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-03-15"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano condizioni da leggere nel testo"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def item(s, coll, iid):
    return next(x for x in s[coll] if x["id"] == iid)


def declared(c, **kw):
    c.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, testo_letto=None,
             riferimento_fonte=None, fonti_ids=[], documenti_ids=[], **kw)
    return c


def no_avviso(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo indicato dall'utente e non incollato")
    s["condizioni"], s["aritmetica"] = [], []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'avviso non incollato: condizioni non leggibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
    return s


class Internationalization(unittest.TestCase):
    def errs(self, s):
        return vin.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_without_pasted_notice_blocked(self):
        s = no_avviso(base())
        self.assertValid(s)
        partial(s, "testo dell'avviso non incollato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")

    def test_no_markets_blocks_data(self):
        s = base(); s["mercati"] = []
        partial(s, "mercati obiettivo non indicati")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s["outcome"], s["aritmetica"] = "BLOCCATO_DA_DATI", []
        s["questions"] = [{"id": "q1", "text": "In quali paesi vuole entrare l'impresa?", "resolves": "mercati"}]
        self.assertValid(s)

    def test_markets_only_declared_or_from_user_documents(self):
        s = base(); m = item(s, "mercati", "m1")
        m.update(status="VERIFICATO", examined=True, source_ref="avviso, punto 3, approvato il 2027-03-01", data_fonte="2027-03-01",
                 note="letto")
        self.assertRejected(s, "i mercati dell'impresa non si leggono nell'avviso")
        s = base(); s["documenti"] = [{"id": "d1", "categoria": "piano_di_internazionalizzazione",
                                       "descrizione": "piano export dell'impresa (esempio)", "fornito": True, "status": "VERIFICATO",
                                       "note": "documento fornito ed esaminato", "examined": True,
                                       "source_ref": "piano export fornito dall'utente, approvato il 2027-02-10", "data_fonte": "2027-02-10", "fonti": []}]
        item(s, "mercati", "m1").update(status="VERIFICATO", examined=True, documenti_ids=["d1"], note="letto nel piano export, pagina 3",
                                        source_ref="piano export fornito dall'utente, approvato il 2027-02-10, pagina 3", data_fonte="2027-02-10")
        self.assertValid(s)
        s = base(); item(s, "mercati", "m1")["modalita_di_ingresso"] = "mercato_prioritario"
        self.assertRejected(s, "modalita_di_ingresso 'mercato_prioritario' non ammessa")

    def test_no_market_data_or_judgement(self):
        for text in ("dimensione del mercato canadese", "mercato in crescita", "paese ad alto potenziale",
                     "il Canada è il mercato più adatto", "cagr del settore"):
            s = base(); item(s, "mercati", "m1")["descrizione"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); item(s, "mercati", "m1")["potenziale"] = "alto"
        self.assertRejected(s, "campo")
        s = base(); item(s, "mercati", "m1")["descrizione"] = "mercato indicato dall'utente, senza dati di contesto"
        self.assertValid(s)

    def test_declared_condition_open_and_arithmetic(self):
        s = base(); declared(item(s, "condizioni", "x2"), valore="tutti i paesi extra UE, ci ha detto il gestore")
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "paesi ammessi riferiti dall'utente")
        s["questions"] = [{"id": "q1", "text": "Può incollare il punto dell'avviso sui paesi ammessi?", "resolves": "x2"}]
        self.assertValid(s)
        s = base(); s["aritmetica"][0].update(operandi=["x4", "x6"])
        self.assertRejected(s, "non entrano nell'aritmetica")
        s = base(); s["aritmetica"][0]["descrizione"] = "quota a fondo perduto dell'impresa"
        self.assertRejected(s, "aritmetica sui valori indicati")

    def test_value_as_written_and_units(self):
        s = base(); item(s, "condizioni", "x10")["valore"] = "entro marzo 2029"
        self.assertRejected(s, "non compaiono nel testo letto")
        s = base(); item(s, "condizioni", "x7")["unita"] = "percentuale"
        self.assertRejected(s, "voci distinte")

    def test_no_acquired_grant_or_approved_loan(self):
        for text in ("contributo acquisito", "finanziamento approvato", "simulazione del rimborso", "sarete finanziati"):
            s = base(); item(s, "condizioni", "x5")["note"] = text
            self.assertRejected(s, "formula di conclusione")

    def test_referral_to_other_repos_by_name(self):
        s = base(); s["rinvii"].append({"skill": "eu-funding-skills", "motivo": "le call UE a gestione diretta si trattano nell'altro repo"})
        self.assertValid(s)
        s["rinvii"].append({"skill": "export-skills", "motivo": "repo non previsto fra i rinvii della skill"})
        self.assertRejected(s, "non è una skill del repo")


if __name__ == "__main__":
    unittest.main()
