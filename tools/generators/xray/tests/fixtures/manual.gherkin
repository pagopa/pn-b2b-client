Feature: Verifica manuale di comunicazioni e notifiche

  @manual @work-item:QA-123
  Scenario: [MANUAL_COMM_1] Verificare il template mail della comunicazione bonaria
    Given Persona fisica
    And Email censita in piattaforma come recapito di cortesia
    When Inviare una comunicazione bonaria ad un destinatario con SercQ attivo
    Then Il template mail prodotto è coerente a quanto disegnato su figma

  @manual @work-item:QA-123
  Scenario: [MANUAL_ANALOG_1] Verificare l'invio della notifica analogica monodestinatario
    Given Persona giuridica che non abbia un indirizzo PEC di piattaforma settato.
    And Persona giuridica che non abbia il servizio SERCQ attivo
    And Persona giuridica che non abbia un indirizzo registrato su national registry
    And 'Test_case_date' >= FeatureUnreachableRefinementPostAARStartDate
    When Inviare notifica analogica monodestinatario AR per PG utilizzando la seguente sequence "XXXXXXX"
    Then La notifica è stata correttamente inviata

  @manual @work-item:QA-123
  Scenario: [MANUAL_ANALOG_2] Verificare la ricezione del feedback analogico M04
    When Verificare la ricezione dell'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04
    Then L'elemento SEND_ANALOG_FEEDBACK.deliveryFailureCause.M04 è stato correttamente ricevuto
