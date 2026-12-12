"""Regole proprie di business-project-designer: per ogni regola un caso ammesso e uno rifiutato."""
import copy, importlib.util, json, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vpd", ROOT / "scripts" / "validate_project_designer.py")
vpd = importlib.util.module_from_spec(spec); spec.loader.exec_module(vpd)
EXAMPLE = json.loads((ROOT / "business-project-designer/references/example-project-designer.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
EMPTY_IND = {"unita": None, "baseline": None, "target": None, "periodo": None, "metodo_rilevazione": None}


def base():
    return copy.deepcopy(EXAMPLE)


def partial(s, reason="restano voci proposte da confermare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def voce(s, vid):
    return next(v for v in s["voci"] if v["id"] == vid)


def propose(v, testo):
    v.update(testo=testo, status="PROPOSTA", note="voce proposta dalla skill, da confermare o compilare dall'utente",
             examined=False, source_ref=None, data_fonte=None, fonti_ids=[], documenti_ids=[])
    if v["componente"] == "indicatori":
        v["indicatore"] = dict(EMPTY_IND)
    return v


class ProjectDesigner(unittest.TestCase):
    def errs(self, s):
        return vpd.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_components_match_dossier_project_fields(self):
        src = (ROOT / "core" / "export_eu_dossier.py").read_text(encoding="utf-8")
        block = re.search(r"project_fields = \{(.*?)\}", src, re.S).group(1)
        self.assertEqual(set(re.findall(r'"(\w+)":', block)), set(vpd.DOSSIER_MAP.values()))
        block = re.search(r"indicator_fields = \{(.*?)\}", src, re.S).group(1)
        self.assertEqual(set(re.findall(r'"(\w+)":', block)), set(vpd.INDICATORE_MAP.values()))

    def test_closed_component_list(self):
        s = base(); voce(s, "v12")["componente"] = "budget"
        self.assertRejected(s, "componente 'budget' non ammesso")

    def test_whole_structure_in_operational_sheet(self):
        s = base(); s["voci"] = [v for v in s["voci"] if v["componente"] != "rischi"]
        self.assertRejected(s, "mancano: rischi")
        s = base(); propose(voce(s, "v12"), "rischi di fornitura dell'impianto")
        partial(s)
        self.assertValid(s)

    def test_proposal_without_values(self):
        s = partial(base()); propose(voce(s, "v12"), "ritardi di consegna oltre 30 giorni")
        self.assertRejected(s, "nessun numero")
        s = partial(base()); v = propose(voce(s, "v12"), "rischi di fornitura dell'impianto"); v["note"] = None
        self.assertRejected(s, "PROPOSTA richiede una nota")
        s = partial(base()); v = propose(voce(s, "v12"), "rischi di fornitura dell'impianto"); v["documenti_ids"] = ["d2"]
        self.assertRejected(s, "nessuna fonte o documento collegato")

    def test_proposal_blocks_complete(self):
        s = base(); propose(voce(s, "v12"), "rischi di fornitura dell'impianto")
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_indicator_values_only_declared_or_read(self):
        s = partial(base()); v = propose(voce(s, "v11"), "consumo di gas del reparto")
        self.assertValid(s)
        v["indicatore"]["target"] = "250.000 Smc"
        self.assertRejected(s, "restano null")
        s = base(); voce(s, "v1")["indicatore"] = dict(EMPTY_IND)
        self.assertRejected(s, "indicatore solo per il componente 'indicatori'")

    def test_incomplete_indicator_keeps_sheet_open(self):
        s = base(); voce(s, "v11")["indicatore"]["baseline"] = None
        self.assertRejected(s, "indicatori senza unità")
        partial(s, "baseline dell'indicatore non dichiarata")
        self.assertValid(s)

    def test_known_item_has_text_open_item_does_not(self):
        s = base(); voce(s, "v6")["testo"] = None
        self.assertRejected(s, "richiede il testo della voce")
        s = partial(base()); voce(s, "v12").update(status="MANCANTE", note=None)
        self.assertRejected(s, "richiede testo null")
        voce(s, "v12")["testo"] = None
        s["questions"] = [{"id": "q1", "text": "Quali rischi prevede per la fornitura dell'impianto?", "resolves": "v12"}]
        self.assertValid(s)

    def test_verified_item_needs_pasted_document(self):
        s = base(); voce(s, "v5")["documenti_ids"] = []
        self.assertRejected(s, "almeno un testo incollato ed esaminato")

    def test_links_between_items(self):
        s = base(); voce(s, "v9")["collegata_a"] = ["v99"]
        self.assertRejected(s, "'v99' non è l'id")
        s = base(); voce(s, "v9")["collegata_a"] = ["v9"]
        self.assertRejected(s, "non contiene la voce stessa")

    def test_project_words_allowed_promises_not(self):
        s = base(); voce(s, "v9")["testo"] = "risparmio energetico e riduzione dei consumi di gas, con un processo più sostenibile"
        self.assertValid(s)
        s = base(); voce(s, "v9")["testo"] = "il progetto sarà finanziato e ridurrà i consumi"
        self.assertRejected(s, "formula di conclusione")
        s = base(); voce(s, "v9")["note"] = "punteggio atteso elevato"
        self.assertRejected(s, "formula di conclusione")

    def test_amounts_only_in_declared_or_read_items(self):
        s = base(); voce(s, "v5")["testo"] = "acquisto dell'impianto per 180.000 euro, come da preventivo"
        self.assertValid(s)
        s = base(); voce(s, "v5")["note"] = "importo di 180.000 euro"
        self.assertRejected(s, "formula di conclusione")

    def test_blocked_sheet_opens_no_proposals(self):
        s = base(); s["intervento"].update(value=None, status="MANCANTE", note=None)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "intervento non indicato dall'utente"
        s["questions"] = [{"id": "q1", "text": "Che cosa volete realizzare con il progetto?", "resolves": "intervento"}]
        self.assertValid(s)
        propose(voce(s, "v12"), "rischi di fornitura dell'impianto")
        self.assertRejected(s, "la skill non apre voci")

    def test_measure_not_applicable_by_declaration(self):
        s = base()
        s["misura"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non aver scelto un bando")
        for f in s["fonti_da_consultare"]:
            f.update(status="NON_APPLICABILE", examined=False, testo_incollato=False, source_ref=None, data_fonte=None,
                     riferimento_fonte=None, note="nessuna misura scelta, come dichiarato nel messaggio dell'utente")
        self.assertValid(s)
        s["misura"]["note"] = "nessuna misura"
        self.assertRejected(s, "assenza dichiarata dall'utente")


if __name__ == "__main__":
    unittest.main()
