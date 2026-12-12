"""Regole proprie di business-funding-eligibility-checker: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vec", ROOT / "scripts" / "validate_eligibility_checker.py")
vec = importlib.util.module_from_spec(spec); spec.loader.exec_module(vec)
EXAMPLE = json.loads((ROOT / "business-funding-eligibility-checker/references/example-eligibility-checker.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="alcune prove sono ancora da documentare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def row(s, rid):
    return next(r for r in s["requisiti"] if r["id"] == rid)


def propose(f):
    f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
             riferimento_fonte=None, note="testo scaricato dall'utente e non incollato")
    return f


def no_avviso(s):
    """Avviso non incollato: fonti PROPOSTA, matrice vuota, domanda che ne chiede il testo."""
    for f in s["fonti_da_consultare"]:
        propose(f)
    s["requisiti"] = []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'avviso non incollato: requisiti non leggibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
    return s


class Eligibility(unittest.TestCase):
    def errs(self, s):
        return vec.validate(s)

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
        s = no_avviso(base()); s["questions"] = [{"id": "q1", "text": "Può incollare il preventivo?", "resolves": "f2"}]
        self.assertRejected(s, "una domanda che ne chieda il testo")

    def test_requirements_only_from_pasted_text(self):
        s = no_avviso(base()); s["requisiti"] = [row(base(), "r1")]
        self.assertRejected(s, "la matrice resta vuota")
        s = base(); propose(s["fonti_da_consultare"][1]); partial(s)
        self.assertRejected(s, "si legge solo in un testo incollato ed esaminato")

    def test_pasted_avviso_needs_rows(self):
        s = base(); s["requisiti"] = []
        self.assertRejected(s, "almeno un requisito letto")

    def test_requirement_from_undated_source_stays_open(self):
        s = base(); f = s["fonti_da_consultare"][0]
        f.update(status="DA_CONFERMARE", data_fonte=None, riferimento_fonte=None, source_ref="avviso incollato dall'utente, punto 3",
                 note="testo incollato senza data: i requisiti letti restano da confermare")
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "avviso incollato senza data")
        s["questions"] = [{"id": "q1", "text": "Quale data di approvazione riporta l'avviso?", "resolves": "f1"}]
        self.assertValid(s)

    def test_requirement_text_and_reference_required(self):
        s = base(); row(s, "r1")["testo_letto"] = None
        self.assertRejected(s, "testo_letto reale richiesto")
        s = base(); row(s, "r1")["riferimento_fonte"] = "n.d."
        self.assertRejected(s, "riferimento_fonte reale richiesto")

    def test_closed_scope_list(self):
        s = base(); row(s, "r1")["ambito"] = "dimensione"
        self.assertRejected(s, "ambito 'dimensione' non ammesso")

    def test_source_words_allowed_only_in_testo_letto(self):
        s = base(); row(s, "r1")["testo_letto"] = "Il richiedente deve avere meno di 250 dipendenti ed è ammissibile se rispetta i requisiti."
        self.assertValid(s)
        s = base(); row(s, "r1")["requisito"] = "il richiedente deve avere sede nel territorio regionale"
        self.assertRejected(s, "formula di conclusione")

    def test_proof_declared_or_verified_with_document(self):
        s = base(); r = row(s, "r1")
        r.update(status="DICHIARATO", note=NOTE, examined=False, source_ref=None, data_fonte=None, documenti_ids=[])
        self.assertValid(s)
        r.update(status="VERIFICATO", examined=True, source_ref="dichiarazione in chat", data_fonte="2026-12-11")
        self.assertRejected(s, "documenti_ids indica almeno un documento fornito")

    def test_proof_amounts_allowed_conclusions_not(self):
        s = base(); row(s, "r3")["prova"] = "preventivo di 180.000 euro per un impianto nuovo di fabbrica"
        self.assertValid(s)
        s = base(); row(s, "r3")["prova"] = "preventivo per impianto nuovo: requisito soddisfatto"
        self.assertRejected(s, "formula di conclusione")
        s = base(); row(s, "r3")["note"] = "prova letta nel preventivo incollato; siete ammissibili"
        self.assertRejected(s, "formula di conclusione")

    def test_proof_not_applicable_only_declared(self):
        s = base(); r = row(s, "r2")
        r["note"] = "il requisito non riguarda questa impresa"
        self.assertRejected(s, "assenza dichiarata dall'utente")

    def test_missing_proof_blocks_complete(self):
        s = base(); r = row(s, "r1")
        r.update(prova=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, documenti_ids=[])
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Quale documento attesta la sede operativa?", "resolves": "r1"}]
        self.assertValid(s)

    def test_proof_conflict_two_documents(self):
        s = base(); r = row(s, "r1")
        r.update(prova=None, status="CONFLITTO_FONTI", note="visura e certificato riportano sedi diverse", examined=False,
                 source_ref=None, data_fonte=None,
                 fonti=[{"source_ref": "visura, sezione sedi", "examined": True, "data_fonte": "2026-12-01", "riportato": "sede operativa A"},
                        {"source_ref": "certificato camerale", "examined": True, "data_fonte": "2026-11-20", "riportato": "sede operativa B"}])
        partial(s, "prova sulla sede in conflitto")
        s["questions"] = [{"id": "q1", "text": "Quale dei due documenti è aggiornato?", "resolves": "r1"}]
        self.assertValid(s)

    def test_no_size_threshold_or_regime_from_memory(self):
        s = base(); s["soggetto"]["note"] = "dichiarato nel messaggio; l'impresa è una PMI"
        self.assertRejected(s, "formula di conclusione")
        s = base(); row(s, "r4")["note"] = "il massimale de minimis è rispettato"
        self.assertRejected(s, "formula di conclusione")
        s = base(); s["soggetto"]["note"] = "l'utente scrive «siamo una PMI con 40 dipendenti» (messaggio del 2026-12-11)"
        self.assertValid(s)
        s = base(); s["requisiti"][0]["pmi"] = True
        self.assertRejected(s, "campo di conclusione")

    def test_blocked_by_data_keeps_read_rows(self):
        s = base(); s["progetto"].update(value=None, status="MANCANTE", note=None)
        r = row(s, "r1"); r.update(prova=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, documenti_ids=[])
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "progetto non indicato dall'utente"
        s["questions"] = [{"id": "q1", "text": "Che cosa volete realizzare con la misura?", "resolves": "progetto"}]
        self.assertValid(s)

    def test_open_question_on_requirement(self):
        s = base(); r = row(s, "r1")
        r.update(prova=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, documenti_ids=[])
        partial(s)
        s["questions"] = [{"id": "q1", "text": "Quale documento prova la sede operativa nel territorio regionale?", "resolves": "r1"}]
        self.assertValid(s)
        s["questions"][0]["text"] = "Possedete il requisito della sede operativa?"
        self.assertRejected(s, "formula di conclusione")


if __name__ == "__main__":
    unittest.main()
