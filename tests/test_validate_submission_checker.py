"""Regole proprie di business-submission-checker: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vsc", ROOT / "scripts" / "validate_submission_checker.py")
vsc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vsc)
EXAMPLE = json.loads((ROOT / "business-submission-checker/references/example-submission-checker.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2027-03-20"


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano controlli da riscontrare sui file"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def row(s, iid):
    return next(x for x in s["controlli"] if x["id"] == iid)


def no_avviso(s):
    for f in s["fonti_da_consultare"]:
        f.update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                 riferimento_fonte=None, note="testo scaricato dall'utente e non incollato")
    s["controlli"] = []
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "testo dell'avviso non incollato: controlli non leggibili"
    s["questions"] = [{"id": "q1", "text": "Può incollare il testo dell'avviso?", "resolves": "f1"}]
    return s


class SubmissionChecker(unittest.TestCase):
    def errs(self, s):
        return vsc.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_without_pasted_avviso_blocked_and_no_controls(self):
        s = no_avviso(base())
        self.assertValid(s)
        partial(s, "testo dell'avviso non incollato")
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s = no_avviso(base()); s["questions"] = [{"id": "q1", "text": "Può incollare gli allegati?", "resolves": "f2"}]
        self.assertRejected(s, "una domanda che ne chieda il testo")
        s = no_avviso(base()); s["controlli"] = [row(base(), "c6")]
        self.assertRejected(s, "nessun controllo a memoria")

    def test_control_read_with_text_point_and_examined_source(self):
        s = base(); row(s, "c1")["testo_letto"] = None
        self.assertRejected(s, "testo_letto reale richiesto")
        s = base(); row(s, "c1")["fonte_id"] = "f9"
        self.assertRejected(s, "'f9' non è l'id")
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", examined=False, testo_incollato=False, source_ref=None,
                                                      data_fonte=None, riferimento_fonte=None, note="non incollato")
        self.assertRejected(s, "non lo è")

    def test_closed_type_list(self):
        s = base(); row(s, "c1")["tipo_controllo"] = "prontezza"
        self.assertRejected(s, "tipo_controllo 'prontezza' non ammesso")

    def test_riscontro_status_mapping(self):
        s = base(); row(s, "c1")["riscontro"] = "superato"
        self.assertRejected(s, "riscontro 'superato' non ammesso")
        s = base(); r = row(s, "c6"); r["riscontro"] = "riscontrato"
        self.assertRejected(s, "riscontro riscontrato con stato DICHIARATO")

    def test_riscontrato_needs_provided_file_and_evidence(self):
        s = base(); row(s, "c1")["evidenza"] = None
        self.assertRejected(s, "evidenza dice che cosa si vede")
        s = base(); s["documenti"][1].update(fornito=False, examined=False, status="DICHIARATO", source_ref=None, data_fonte=None,
                                             note="file citato nel messaggio dell'utente e non fornito")
        self.assertRejected(s, "un file citato e non fornito non si riscontra")

    def test_declared_on_file_element_stays_open(self):
        s = base(); r = row(s, "c3")
        r.update(riscontro="dichiarato", evidenza=None, documenti_ids=[], status="DICHIARATO", examined=False, source_ref=None,
                 data_fonte=None, note="l'utente scrive nel messaggio del 2027-03-20 «la firma l'ha messa il legale rappresentante»")
        self.assertRejected(s, "COMPLETO incompatibile")
        partial(s, "firma dichiarata, file firmato da allegare")
        s["questions"] = [{"id": "q1", "text": "Può allegare il file firmato della domanda?", "resolves": "c3"}]
        self.assertValid(s)
        r["evidenza"] = "busta di firma"
        self.assertRejected(s, "evidenza null")

    def test_declared_channel_closes(self):
        self.assertEqual(row(base(), "c6")["riscontro"], "dichiarato")
        self.assertValid(base())

    def test_no_file_provided_keeps_partial(self):
        s = base()
        for d in s["documenti"]:
            d.update(fornito=False, examined=False, status="DICHIARATO", source_ref=None, data_fonte=None,
                     note="file citato nel messaggio dell'utente e non fornito")
        for r in s["controlli"]:
            if r["riscontro"] in ("riscontrato", "non_riscontrato"):
                r.update(riscontro="da_confermare", evidenza=None, status="DA_CONFERMARE", examined=False, source_ref=None,
                         data_fonte=None, note="file non fornito")
        partial(s, "file della domanda non forniti")
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "nessun file della domanda fornito")

    def test_avviso_read_needs_controls(self):
        s = base(); s["controlli"] = []
        self.assertRejected(s, "almeno un controllo letto")

    def test_no_readiness_or_sending(self):
        for text in ("domanda pronta per l'invio", "controlli superati", "tutto in ordine, potete inviare", "PASS",
                     "abbiamo caricato la domanda sulla piattaforma"):
            s = base(); row(s, "c1")["note"] = text
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["pronto_per_invio"] = True
        self.assertRejected(s, "campo di conclusione")
        s = base(); row(s, "c1")["note"] = "preventivi trovati nel file fornito, pagina 2"
        self.assertValid(s)

    def test_neutral_question_and_quoted_text(self):
        s = partial(base(), "file da confermare")
        r = row(s, "c1"); r.update(riscontro="da_confermare", status="DA_CONFERMARE", note="file illeggibile in parte")
        s["questions"] = [{"id": "q1", "text": "Quale file contiene i preventivi pronti per l'invio?", "resolves": "c1"}]
        self.assertValid(s)
        row(s, "c2")["testo_letto"] = "La domanda deve essere pronta per l'invio entro le ore 12:00."
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
