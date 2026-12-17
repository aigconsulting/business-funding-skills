"""Regole proprie di business-funding-opportunity-finder: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vof", ROOT / "scripts" / "validate_opportunity_finder.py")
vof = importlib.util.module_from_spec(spec); spec.loader.exec_module(vof)
EXAMPLE = json.loads((ROOT / "business-funding-opportunity-finder/references/example-opportunity-finder.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="alcuni dati della misura sono ancora da leggere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def missing(o):
    o.update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    return o


def declared(o, value):
    o.update(value=value, status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, fonti=[])
    return o


def propose_all(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo non incollato")
    return s


class Finder(unittest.TestCase):
    def errs(self, s):
        return vof.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_page_opened_with_reading_tool_counts_as_read(self):
        s = base()
        f = next(x for x in s["fonti_da_consultare"] if x["id"] == "f1")
        f.update(source_ref="https://www.incentivi.gov.it/it/catalogo/esempio, " + f["source_ref"],
                 note="avviso aperto con lo strumento di lettura web; data di consultazione")
        self.assertValid(s)

    def test_example_passes(self):
        self.assertValid(base())

    def test_empty_register_blocks(self):
        s = propose_all(base()); s["misure"] = []; s["rinvii"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuna misura citata dall'utente né letta in un testo"
        s["questions"] = [{"id": "q1", "text": "Quale avviso o misura avete individuato?", "resolves": "misure"}]
        self.assertValid(s)
        partial(s, "nessuna misura citata dall'utente né letta in un testo")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s["outcome"] = "BLOCCATO_DA_DATI"; s["questions"] = []
        self.assertRejected(s, "almeno una domanda")

    def test_minimal_item_from_unnamed_measure(self):
        s = propose_all(base()); m = s["misure"][0]
        m.update(misura="il bando della Regione per la digitalizzazione, con le parole dell'utente", status="DICHIARATO",
                 note=NOTE, examined=False, source_ref=None, data_fonte=None)
        declared(m["ente"], "Regione, come detta dall'utente")
        missing(m["stato_avviso"]); missing(m["scadenza_letta"])
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"},
                          {"id": "q2", "text": "Quale scadenza riporta l'avviso?", "resolves": "m1.scadenza_letta"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_status_closed_list(self):
        s = base(); s["misure"][0]["stato_avviso"]["value"] = "attivo"
        self.assertRejected(s, "value 'attivo' non ammesso")

    def test_status_declared_in_chat_never_verified(self):
        s = base(); m = s["misure"][0]
        declared(m["stato_avviso"], "aperto")
        self.assertValid(s)
        m["stato_avviso"].update(status="VERIFICATO", note="ve lo confermo io, scrive l'utente")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_deadline_as_written_never_calculated(self):
        s = base(); s["misure"][0]["scadenza_letta"]["value"] = "entro 60 giorni dalla pubblicazione, come scritto al punto 2"
        self.assertValid(s)
        s["misure"][0]["scadenza_letta"]["value"] = "30 aprile 2027: mancano 20 giorni"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["misure"][0]["note"] = "l'avviso resterà aperto fino alla scadenza"
        self.assertRejected(s, "formula di conclusione")

    def test_examined_item_needs_pasted_text(self):
        s = propose_all(base()); partial(s)
        self.assertRejected(s, "almeno un testo incollato ed esaminato")

    def test_conflict_between_avviso_and_page(self):
        s = base(); sc = s["misure"][0]["scadenza_letta"]
        sc.update(value=None, status="CONFLITTO_FONTI", note="avviso e pagina riportano scadenze diverse", examined=False,
                  source_ref=None, data_fonte=None,
                  fonti=[{"source_ref": "avviso, punto 7", "examined": True, "data_fonte": "2026-11-14", "riportato": "31 marzo 2027"},
                         {"source_ref": "pagina della misura", "examined": True, "data_fonte": "2026-12-09", "riportato": "30 aprile 2027"}])
        partial(s, "scadenza in conflitto fra avviso e pagina")
        s["questions"] = [{"id": "q1", "text": "Quale dei due testi fa fede per la scadenza?", "resolves": "m1.scadenza_letta"}]
        self.assertValid(s)
        sc["fonti"] = sc["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")

    def test_question_on_closed_subfact_rejected(self):
        s = partial(base())
        s["questions"] = [{"id": "q1", "text": "Quale scadenza riporta l'avviso?", "resolves": "m1.scadenza_letta"}]
        self.assertRejected(s, "ha stato VERIFICATO")

    def test_document_cited_not_provided(self):
        s = partial(base())
        s["documenti"] = [{"id": "d1", "categoria": "comunicazione_ente", "descrizione": "PEC dell'agenzia sulla proroga",
                           "fornito": False, "status": "DICHIARATO", "note": "citata nel messaggio dell'utente del 2026-12-11",
                           "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}]
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo della PEC?", "resolves": "d1"}]
        self.assertValid(s)
        s["documenti"][0].update(status="VERIFICATO")
        self.assertRejected(s, "non può essere esaminato né VERIFICATO")

    def test_blocked_sheet_opens_no_items(self):
        s = propose_all(base())
        missing(s["finalita"])
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "finalità non indicata dall'utente"
        s["questions"] = [{"id": "q1", "text": "Che cosa volete finanziare?", "resolves": "finalita"}]
        m = s["misure"][0]
        m.update(misura="Avviso Transizione Verde, citato dall'utente", status="DICHIARATO", note=NOTE, examined=False,
                 source_ref=None, data_fonte=None)
        for k in ("ente", "stato_avviso", "scadenza_letta"):
            missing(m[k])
        self.assertValid(s)
        m.update(misura=None, status="MANCANTE", note=None)
        self.assertRejected(s, "voce MANCANTE in una scheda bloccata")

    def test_no_recommendation(self):
        s = base(); s["misure"][0]["note"] = "titolo letto nell'avviso; è la misura più conveniente"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["misure"][0]["raccomandata"] = True
        self.assertRejected(s, "campo di conclusione")

    def test_neutral_scope_question_allowed(self):
        s = propose_all(base()); s["misure"] = []; s["rinvii"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuna misura citata dall'utente"
        s["questions"] = [{"id": "q1", "text": "Quale misura deve coprire la scheda?", "resolves": "misure"}]
        self.assertValid(s)
        s["questions"][0]["text"] = "Quale bando dovete scegliere?"
        self.assertRejected(s, "formula di conclusione")

    def test_essential_priority(self):
        s = propose_all(base()); s["misure"] = []; s["rinvii"] = []
        missing(s["finalita"])
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuna misura e finalità non indicata"
        s["questions"] = [{"id": "q1", "text": "Che cosa volete finanziare?", "resolves": "finalita"},
                          {"id": "q2", "text": "Quale avviso o misura avete individuato?", "resolves": "misure"}]
        self.assertValid(s)
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"},
                          {"id": "q2", "text": "Che cosa volete finanziare?", "resolves": "finalita"},
                          {"id": "q3", "text": "Quale avviso o misura avete individuato?", "resolves": "misure"}]
        self.assertRejected(s, "priorità ai dati essenziali")


if __name__ == "__main__":
    unittest.main()
