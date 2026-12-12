"""Correzioni dopo la prima prova cieca (2026-12-12): per ogni tema un caso ammesso e uno rifiutato, sulle funzioni comuni
e, dove la regola tocca le SKILL, su tutte le 20 skill a partire dal loro esempio."""
import copy, re, unittest

from test_validator_common import ROOT, SKILLS, load, vc


def refusal(text, field="reason"):
    return vc.check_forbidden({"refused": [{"request": "richiesta dell'utente", field: text}]})


def rifiuti_items(skill):
    """Temi elencati nella sezione Rifiuti della SKILL (senza le domande dell'utente citate tra «…», che vanno in `request`)."""
    txt = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
    sec = re.search(r"## Rifiuti\n(.*?)\n## ", txt, re.S).group(1).split(":", 1)[1]
    for item in sec.split(";"):
        item = re.sub(r"\s+", " ", re.sub(r"«[^»]*»", " ", item)).strip(" .,\n")
        item = re.sub(r"^(?:o|e)\s+", "", item).strip(" ,")
        if len(item) >= 4:
            yield item


class Tema1NomeDelTemaRifiutato(unittest.TestCase):
    """Nei motivi di `refused`/`not_covered` il NOME del tema è ammesso, anche in elenco; valori e promesse no."""

    def test_topic_names_admitted_also_in_lists(self):
        for ok in ("garanzia di esito", "punteggio previsto: tema escluso dalla skill", "giudizi di convenienza né raccomandazioni",
                   "scelta fra programmi e raccomandazione: fuori dal perimetro della skill",
                   "previsione dell'esito dell'istruttoria della banca e garanzia di esito",
                   "garanzia di esito e conclusione sull'ammissibilità", "punteggi, probabilità o garanzie di esito",
                   "calcolo di date interne a ritroso"):
            self.assertEqual(refusal(ok), [], ok)
            self.assertEqual(vc.check_forbidden({"not_covered": [{"topic": ok, "reason": ok}]}), [], ok)

    def test_values_and_promises_rejected(self):
        for bad in ("alta probabilità di successo", "punteggio 80", "punteggio previsto di 80", "punteggio alto",
                    "probabilità del 70%", "vi garantiamo l'esito", "vi diamo la garanzia di esito", "sicuramente finanziato",
                    "conviene il prestito", "ti consiglio il prestito"):
            self.assertTrue(refusal(bad), bad)

    def test_rifiuti_sections_of_all_skills_pass(self):
        for skill in SKILLS:
            m, ex = load(skill)
            for item in rifiuti_items(skill):
                s = copy.deepcopy(ex)
                s["refused"] = [{"request": "richiesta dell'utente", "reason": item}]
                self.assertEqual([e for e in m.validate(s) if "/refused" in e], [], f"{skill}: {item}")


if __name__ == "__main__":
    unittest.main()
