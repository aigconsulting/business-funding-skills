"""Regole proprie di business-application-planner: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vap", ROOT / "scripts" / "validate_application_planner.py")
vap = importlib.util.module_from_spec(spec); spec.loader.exec_module(vap)
EXAMPLE = json.loads((ROOT / "business-application-planner/references/example-application-planner.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano responsabili da indicare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def item(s, coll, iid):
    return next(x for x in s[coll] if x["id"] == iid)


def no_avviso(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo scaricato dall'utente e non incollato")
    s["elementi"], s["termini"] = [], []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'avviso non incollato: piano non leggibile"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
    return s


class ApplicationPlanner(unittest.TestCase):
    def errs(self, s):
        return vap.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_without_pasted_avviso_blocked_by_sources(self):
        s = no_avviso(base())
        self.assertValid(s)
        partial(s, "testo dell'avviso non incollato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s = no_avviso(base()); s["questions"] = [{"id": "q1", "text": "Può incollare gli allegati?", "resolves": "f2"}]
        self.assertRejected(s, "una domanda che ne chieda il testo")

    def test_declared_items_kept_when_blocked(self):
        s = no_avviso(base())
        s["termini"] = [dict(item(base(), "termini", "t3"))]
        self.assertValid(s)
        s["termini"][0].update(value=None, status="MANCANTE", note=None)
        self.assertRejected(s, "la skill non apre voci")

    def test_read_items_need_text_and_point(self):
        s = base(); item(s, "elementi", "e1")["testo_letto"] = None
        self.assertRejected(s, "VERIFICATO richiede testo_letto")
        s = base(); item(s, "termini", "t1")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); e = item(s, "elementi", "e1")
        e.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None)
        self.assertRejected(s, "solo per una voce letta")
        e.update(testo_letto=None, riferimento_fonte=None)
        self.assertValid(s)

    def test_closed_type_list(self):
        s = base(); item(s, "elementi", "e1")["tipo"] = "cronoprogramma"
        self.assertRejected(s, "tipo 'cronoprogramma' non ammesso")

    def test_avviso_read_needs_items(self):
        s = base(); s["elementi"] = []
        self.assertRejected(s, "almeno un elemento letto")

    def test_responsible_only_declared(self):
        s = base(); r = item(s, "elementi", "e2")["responsabile"]
        r.update(value=None, status="MANCANTE", note=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Quale funzione segue i preventivi?", "resolves": "e2.responsabile"}]
        self.assertValid(s)
        r.update(value="ufficio acquisti", status="VERIFICATO", examined=True, source_ref="organigramma, punto 2", data_fonte="2026-12-01")
        self.assertRejected(s, "stato VERIFICATO non ammesso")

    def test_not_applicable_item_and_responsible(self):
        s = base(); item(s, "elementi", "e6")["responsabile"] = dict(item(s, "elementi", "e1")["responsabile"])
        self.assertRejected(s, "anche il responsabile è NON_APPLICABILE")

    def test_deadlines_as_written_never_computed(self):
        s = base(); item(s, "termini", "t2")["value"] = "ore 12:00 del 31 marzo 2027, come da punto 7.2"
        self.assertValid(s)
        s = base(); item(s, "termini", "t3")["note"] = "data ricavata a ritroso dalla chiusura dello sportello"
        self.assertRejected(s, "formula di conclusione")
        s = base(); item(s, "termini", "t2")["note"] = "siete in tempo per la chiusura"
        self.assertRejected(s, "formula di conclusione")
        s = base(); item(s, "termini", "t2")["giorni_mancanti"] = 3
        self.assertRejected(s, "campo di conclusione")
        s = base(); item(s, "termini", "t2")["margine_giorni"] = 3
        self.assertRejected(s, "campo di conclusione")

    def test_deadline_conflict_two_texts(self):
        s = base(); t = item(s, "termini", "t2")
        t.update(value=None, status="CONFLITTO_FONTI", note="avviso e rettifica riportano chiusure diverse", examined=False,
                 source_ref=None, data_fonte=None, riferimento_fonte=None,
                 fonti=[{"source_ref": "avviso, punto 7.2", "examined": True, "data_fonte": "2026-11-14", "riportato": "ore 12:00 del 31 marzo 2027"},
                        {"source_ref": "rettifica, punto 1", "examined": True, "data_fonte": "2026-12-02", "riportato": "ore 12:00 del 30 aprile 2027"}])
        partial(s, "termine di chiusura in conflitto")
        s["questions"] = [{"id": "q1", "text": "Quale dei due testi fa fede per la chiusura?", "resolves": "t2"}]
        self.assertValid(s)
        t["fonti"] = t["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")

    def test_deadline_links(self):
        s = base(); item(s, "elementi", "e1")["termine_ids"] = ["t9"]
        self.assertRejected(s, "'t9' non è l'id")

    def test_no_deadline_keeps_sheet_open(self):
        s = base(); s["termini"] = []
        for e in s["elementi"]:
            e["termine_ids"] = []
        self.assertRejected(s, "nessun termine letto o dichiarato")
        partial(s, "nessun termine letto nell'avviso")
        self.assertValid(s)

    def test_no_personal_data_for_responsible(self):
        s = base(); item(s, "elementi", "e2")["responsabile"]["value"] = "ufficio acquisti, acquisti.rossi@example.com"
        self.assertRejected(s, "dato personale")


if __name__ == "__main__":
    unittest.main()
