import unittest
import json
from pathlib import Path

from preview import preview, review_report


FIXTURE = Path(__file__).parent / "fixtures" / "manual.gherkin"
REFERENCE = Path(__file__).parent / "fixtures" / "jira_screenshot_reference.json"


class PreviewTests(unittest.TestCase):
    def test_selects_exact_manual_tag_and_groups_gherkin_into_manual_step(self):
        result = preview(FIXTURE.read_text(encoding="utf-8"))
        test_set = result["test_sets"][0]
        self.assertEqual(test_set["qa_epic"], "QA-123")
        self.assertEqual(test_set["summary"], "Verifica manuale di comunicazioni e notifiche")
        self.assertEqual([test["summary"] for test in test_set["tests"]],
                         ["[MANUAL_COMM_1] Verificare il template mail della comunicazione bonaria",
                          "[MANUAL_ANALOG_1] Verificare l'invio della notifica analogica monodestinatario",
                          "[MANUAL_ANALOG_2] Verificare la ricezione del feedback analogico M04"])
        self.assertEqual([test["scenario_id"] for test in test_set["tests"]],
                         ["MANUAL_COMM_1", "MANUAL_ANALOG_1", "MANUAL_ANALOG_2"])
        self.assertEqual(test_set["tests"][0]["test_type"], "Manual")
        self.assertIn("Scenario: [MANUAL_COMM_1] Verificare il template mail", test_set["tests"][0]["gherkin"])
        self.assertNotIn("notifica analogica", test_set["tests"][0]["gherkin"])
        self.assertEqual(test_set["tests"][0]["steps"], [{
            "action": "Inviare una comunicazione bonaria ad un destinatario con SercQ attivo",
            "data": ["• Persona fisica",
                     "• Email censita in piattaforma come recapito di cortesia"],
            "expected_result": "Il template mail prodotto è coerente a quanto disegnato su figma",
        }])
        second_steps = test_set["tests"][1]["steps"]
        self.assertEqual(len(second_steps), 1)
        self.assertEqual(len(second_steps[0]["data"]), 4)
        third_steps = test_set["tests"][2]["steps"]
        self.assertEqual(len(third_steps), 1)
        self.assertEqual(third_steps[0]["data"], [])
        self.assertEqual(third_steps[0]["expected_result"],
                         "L'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04 è stato correttamente ricevuto")

    def test_review_matches_reference_and_detects_changed_field(self):
        result = preview(FIXTURE.read_text(encoding="utf-8"))
        reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
        report, matches = review_report(result, reference)
        self.assertTrue(matches)
        self.assertIn("Test count: MATCH", report)
        self.assertIn("Source Gherkin:", report)
        reference["tests"][0]["steps"][0]["action"] = "different action"
        report, matches = review_report(result, reference)
        self.assertFalse(matches)
        self.assertIn("Screenshot transcription: DIFFERENT", report)

    def test_similar_tag_does_not_select_scenarios(self):
        source = FIXTURE.read_text(encoding="utf-8").replace("@manual @work-item", "@manual-archiving @work-item")
        self.assertIsNone(preview(source))

    def test_rejects_manual_outline_with_examples(self):
        source = """@work-item:QA-456
Feature: Esempio
  @manual
  Scenario Outline: [EXAMPLE_1] Verificare <valore>
    When uso <valore>
    Then ottengo <risultato>
    Examples:
      | valore | risultato |
      | uno    | 1         |
"""
        with self.assertRaisesRegex(ValueError, "Scenario without Examples"):
            preview(source)

    def test_feature_tag_does_not_mark_all_scenarios_manual(self):
        source = """@manual
Feature: Esempio
  Scenario: Automatico
    Given una condizione
"""
        self.assertIsNone(preview(source))

    def test_groups_scenarios_by_work_item_and_requires_both_tags(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123 @work-item:QA-456
  Scenario: [SHARED_1] Condiviso
    When eseguo un’azione
  @manual @work-item:QA-456
  Scenario: [ONLY_456] Solo QA-456
    When eseguo un’azione
  @work-item:QA-123
  Scenario: [AUTOMATED_1] Automatico
    Given una condizione
"""
        result = preview(source)
        self.assertEqual([group["qa_epic"] for group in result["test_sets"]],
                         ["QA-123", "QA-456"])
        self.assertEqual([[test["summary"] for test in group["tests"]]
                          for group in result["test_sets"]],
                         [["[SHARED_1] Condiviso"],
                          ["[SHARED_1] Condiviso", "[ONLY_456] Solo QA-456"]])

    def test_rejects_invalid_work_item_on_manual_scenario(self):
        source = """Feature: Esempio
  @manual @work-item:QA-abc
  Scenario: [INVALID_1] Errato
    Given una condizione
"""
        with self.assertRaisesRegex(ValueError, "expected QA-<number>"):
            preview(source)

    def test_rejects_manual_scenario_without_id(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123
  Scenario: Senza identificativo
    When eseguo l'operazione
    Then vedo il risultato
"""
        with self.assertRaisesRegex(ValueError, "ID in brackets"):
            preview(source)

    def test_rejects_manual_scenario_without_work_item(self):
        source = """Feature: Esempio
  @manual
  Scenario: [MISSING_EPIC] Senza Epic
    When eseguo l'operazione
    Then vedo il risultato
"""
        with self.assertRaisesRegex(ValueError, "needs @work-item"):
            preview(source)

    def test_rejects_feature_background_for_manual_scenario(self):
        source = """Feature: Esempio
  Background:
    Given un utente attivo
  @manual @work-item:QA-123
  Scenario: [WITH_BACKGROUND] Un caso manuale
    When eseguo l'operazione
    Then vedo il risultato
"""
        with self.assertRaisesRegex(ValueError, "cannot use Feature Background"):
            preview(source)

    def test_rejects_duplicate_manual_id_in_same_epic(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123
  Scenario: [SAME_ID] Primo caso
    When eseguo la prima operazione
  @manual @work-item:QA-123
  Scenario: [SAME_ID] Secondo caso
    When eseguo la seconda operazione
"""
        with self.assertRaisesRegex(ValueError, "Duplicate manual scenario ID"):
            preview(source)

    def test_rejects_manual_scenario_inside_rule(self):
        source = """Feature: Esempio
  Rule: Un requisito
    @manual @work-item:QA-123
    Scenario: [IN_RULE] Un caso manuale
      When eseguo l'operazione
      Then vedo il risultato
"""
        self.assertIsNone(preview(source, target_epic="QA-456"))
        with self.assertRaisesRegex(ValueError, "inside Rule"):
            preview(source)

    def test_multiple_actions_and_assertions(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123
  Scenario: [TWO_ACTIONS] Due operazioni
    Given un utente attivo
    And un account valido
    When invio la richiesta
    And confermo l'operazione
    Then compare un messaggio
    And lo stato è aggiornato
    When ricarico la pagina
    Then il nuovo stato rimane visibile
"""
        steps = preview(source)["test_sets"][0]["tests"][0]["steps"]
        self.assertEqual(steps[0], {
            "action": "• invio la richiesta\n• confermo l'operazione",
            "data": ["• un utente attivo", "• un account valido"],
            "expected_result": "compare un messaggio",
        })
        self.assertEqual(steps[1], {"action": "-", "data": ["-"],
                                    "expected_result": "lo stato è aggiornato"})
        self.assertEqual(steps[2], {"action": "ricarico la pagina", "data": [],
                                    "expected_result": "il nuovo stato rimane visibile"})

    def test_separate_checks_keep_details_with_their_clause(self):
        source = """Feature: Privacy
  @manual @work-item:QA-20155
  Scenario: [TOS_DATAPRIVACY_02] Informativa
    Given un ente
      | ruolo | amministratore |
    When apro il link
    Then vedo la pagina
    And leggo i dati
      | codice | 200 |
    But non vedo errori
    Then posso navigare
"""
        tests = preview(source)["test_sets"][0]["tests"]
        self.assertEqual(len(tests), 1)
        self.assertEqual(tests[0]["steps"], [
            {"action": "apro il link", "data": ["un ente\nruolo | amministratore"],
             "expected_result": "vedo la pagina"},
            {"action": "-", "data": ["-"], "expected_result": "leggo i dati\ncodice | 200"},
            {"action": "-", "data": ["-"], "expected_result": "non vedo errori"},
            {"action": "-", "data": ["-"], "expected_result": "posso navigare"},
        ])

    def test_rejects_manual_scenario_with_only_preconditions(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123
  Scenario: [SETUP_ONLY] Solo precondizioni
    Given un utente attivo
    And un account valido
"""
        with self.assertRaisesRegex(ValueError, "contains only preconditions.*SETUP_ONLY"):
            preview(source)

    def test_rejects_given_after_action_instead_of_dropping_it(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123
  Scenario: [LATE_SETUP] Condizione tardiva
    When invio la richiesta
    Given un'altra condizione
"""
        with self.assertRaisesRegex(ValueError, "Given after an action"):
            preview(source)

    def test_keeps_assertion_table_in_expected_result(self):
        source = """Feature: Esempio
  @manual @work-item:QA-123
  Scenario: [TABLE] Risultato tabellare
    When invio la richiesta
    Then vedo i valori
      | codice | 200 |
"""
        step = preview(source)["test_sets"][0]["tests"][0]["steps"][0]
        self.assertEqual(step["expected_result"], "vedo i valori\ncodice | 200")
        self.assertEqual(step["data"], [])


if __name__ == "__main__":
    unittest.main()
