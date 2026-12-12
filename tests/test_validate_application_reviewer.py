"""Regole proprie di business-application-reviewer: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("var", ROOT / "scripts" / "validate_application_reviewer.py")
var = importlib.util.module_from_spec(spec); spec.loader.exec_module(var)
EXAMPLE = json.loads((ROOT / "business-application-reviewer/references/example-application-reviewer.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano riscontri da confermare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def row(s, rid):
    return next(r for r in s["riscontri"] if r["id"] == rid)


def bozza_not_pasted(s):
    s["documenti"][0].update(fornito=False, status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None)
    s["riscontri"] = []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "bozza citata e non incollata: riscontri non possibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo della bozza?", "resolves": "d1"}]
    return s


class ApplicationReviewer(unittest.TestCase):
    def errs(self, s):
        return var.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_draft_not_pasted_blocks(self):
        s = bozza_not_pasted(base())
        self.assertValid(s)
        s["riscontri"] = [row(base(), "r1")]
        self.assertRejected(s, "non si fa alcun riscontro")
        s = bozza_not_pasted(base()); s["questions"] = [{"id": "q1", "text": "Può incollare gli allegati?", "resolves": "f2"}]
        self.assertRejected(s, "serve una domanda che ne chieda il testo")

    def test_draft_listed_as_document(self):
        s = bozza_not_pasted(base()); s["documenti"] = []
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
        self.assertRejected(s, "si elenca come documento bozza_o_domanda")

    def test_avviso_not_pasted_blocks(self):
        s = base()
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                     riferimento_fonte=None, note="avviso scaricato e non incollato")
        s["riscontri"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "avviso non incollato: elementi non leggibili"
        s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
        self.assertValid(s)

    def test_both_pasted_need_rows(self):
        s = base(); s["riscontri"] = []
        self.assertRejected(s, "almeno un riscontro")

    def test_closed_labels(self):
        s = base(); row(s, "r1")["riscontro"] = "parziale"
        self.assertRejected(s, "riscontro 'parziale' non ammesso")
        s = base(); row(s, "r1")["tipo_elemento"] = "qualita_testo"
        self.assertRejected(s, "tipo_elemento 'qualita_testo' non ammesso")

    def test_label_and_status_consistent(self):
        s = base(); r = row(s, "r1")
        r.update(riscontro="da_confermare", punto_bozza=None)
        self.assertRejected(s, "riscontro da_confermare con stato VERIFICATO")
        r.update(status="DA_CONFERMARE", note="la sezione è incollata solo in parte", examined=False, source_ref=None, data_fonte=None)
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Può incollare il quadro B.1 per intero?", "resolves": "r1"}]
        self.assertValid(s)

    def test_present_needs_point_absent_has_none(self):
        s = base(); row(s, "r1")["punto_bozza"] = None
        self.assertRejected(s, "punto_bozza indica dove")
        s = base(); row(s, "r2")["punto_bozza"] = "quadro B.3"
        self.assertRejected(s, "punto_bozza null")

    def test_present_absent_only_on_pasted_draft(self):
        s = base(); row(s, "r1")["documenti_ids"] = []
        self.assertRejected(s, "documenti_ids indica la bozza incollata")

    def test_undated_draft_keeps_rows_open(self):
        s = base(); d = s["documenti"][0]
        d.update(status="DA_CONFERMARE", data_fonte=None, source_ref="bozza della domanda incollata dall'utente, testo integrale",
                 note="bozza incollata senza data")
        for r in s["riscontri"]:
            if r["riscontro"] in ("presente", "assente"):
                r.update(status="DA_CONFERMARE", data_fonte=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "bozza senza data")
        s["questions"] = [{"id": "q1", "text": "Quale data riporta la bozza?", "resolves": "d1"}]
        self.assertValid(s)

    def test_element_only_from_pasted_avviso(self):
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None,
                                                      data_fonte=None, riferimento_fonte=None, note="allegato non incollato")
        partial(s)
        self.assertRejected(s, "si legge solo in un testo incollato ed esaminato")

    def test_no_quality_judgement(self):
        for bad in ("sezione ottima e ben scritta", "argomentazione debole", "la domanda è incompleta",
                    "andrebbe aggiunto un paragrafo", "punto di forza della domanda"):
            s = base(); row(s, "r1")["note"] = bad
            self.assertRejected(s, "formula di conclusione")
        s = base(); row(s, "r1")["note"] = "sezione trovata nel quadro B.1 della bozza incollata"
        self.assertValid(s)
        s = base(); row(s, "r1")["punti_di_forza"] = []
        self.assertRejected(s, "campo di conclusione")

    def test_no_score_or_probability(self):
        s = base(); s["riscontri"][0]["note"] = "alta probabilità di finanziamento"
        self.assertRejected(s, "formula di conclusione")
        s = partial(base(), "richieste di punteggio rifiutate")
        s["refused"] = [{"request": "che punteggio prevedi?", "reason": "la skill non prevede il punteggio di merito né la probabilità di finanziamento"}]
        self.assertValid(s)

    def test_avviso_words_allowed_in_testo_letto(self):
        s = base(); row(s, "r1")["testo_letto"] = "La domanda deve comprendere una descrizione completa e di qualità del progetto."
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
