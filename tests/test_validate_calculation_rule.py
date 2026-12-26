import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_calculation_rule import states, validate  # noqa: E402

EXAMPLE = json.loads(
    (ROOT / "business-funding-calculation-rule/references/example-calculation-rule.json").read_text(encoding="utf-8"))


class CalculationRule(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(EXAMPLE)

    def fails(self, text):
        errors = validate(self.d)
        self.assertTrue(any(text in e for e in errors), errors)

    def test_example(self):
        self.assertEqual(validate(self.d), [])

    def test_value_must_be_in_the_quote(self):
        self.d["valori"][1]["valore"] = 4.1
        self.fails("non contiene il valore")

    def test_numbers_in_formulas_need_a_source(self):
        self.d["passaggi"][0]["formula"] = "PMT(tasso/4,16,-investimento)"
        self.fails("numero senza fonte")

    def test_unknown_names_and_functions(self):
        for formula in ("investimento*aliquota", "WEBSERVICE(tasso)", "contributo", "MIN"):
            self.d["passaggi"][0]["formula"] = formula
            self.fails("nome sconosciuto")

    def test_symbols(self):
        self.d["passaggi"][0]["formula"] = "tasso&\"x\""
        self.fails("simbolo non ammesso")

    def test_result_reads_the_rule(self):
        self.d["passaggi"] = [{"nome": "x", "etichetta": "X", "formula": "investimento*1"}]
        self.fails("nessun valore della fonte")

    def test_blocked_has_no_calculation(self):
        self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.d["outcome_reason"] = "Manca la frequenza delle rate."
        self.fails("devono essere vuoti")
        self.d.update(valori=[], limiti=[], passaggi=[])
        self.assertEqual(validate(self.d), [])
        self.d["outcome"] = "BLOCCATO_DA_DATI"
        self.fails("manca la domanda")

    def test_hypothesis_is_an_amount(self):
        self.d["valori"][0].update(origine="ipotesi")
        self.assertEqual(validate(self.d), [])
        self.d["valori"][0].update(unita="anni")
        self.fails("solo un importo in euro")

    def test_numbers_as_written(self):
        self.assertTrue(states("fino a 2,5 milioni di euro", 2500000, "€"))
        self.assertTrue(states("importo massimo di 60.000,00 euro", 60000, "€"))
        self.assertTrue(states("rate semestrali posticipate", 2, "rate all'anno"))
        self.assertTrue(states("nella misura del 40 per cento", 40, "%"))
        self.assertFalse(states("entro 40 giorni", 40, "%"))
        self.assertFalse(states("fino a 2,5 milioni di euro", 250000, "€"))


if __name__ == "__main__":
    unittest.main()
