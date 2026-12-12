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
  Scenario: [MANUAL_PURPOSE_1] Creazione di una bozza e verifica delle informazioni generali   
    Given l'utente si trova nella home page della piattaforma
    And l'e-service previsto dai dati di test è associabile al fruitore "Comune"

    When l'utente seleziona "Fruizione" nel menu laterale sinistro
    Then il sottomenu "Fruizione" è espanso e contiene la voce "Finalità inoltrate"

    When l'utente seleziona "Finalità inoltrate"
    Then è visualizzata la pagina "Le mie finalità inoltrate"
    And il pulsante "Crea nuovo" è visibile, blu e posizionato in alto a destra

    When l'utente seleziona "Crea nuovo"
    Then è visualizzata la pagina "Crea finalità"

    When l'utente seleziona "Comune" come fruitore e l'e-service previsto dai dati di test
    Then i campi "Fruitore" ed "E-service da associare" mostrano i rispettivi valori selezionati

    When l'utente seleziona "Crea bozza"
    Then è visualizzato il primo step di modifica con la scheda "Informazioni generali" attiva
    And il campo "Nome della finalità*" è visibile, contrassegnato come obbligatorio e precompilato nel formato "Nuova finalità gg/mm/aaaa 00:00"
    And sotto il campo è presente il testo di aiuto "Ti aiuterà a distinguerla dalle altre. Min 5 caratteri, max 60 caratteri"
    And l'area di testo "Descrizione finalità*" è visibile, contrassegnata come obbligatoria e vuota, con testo di aiuto "Min 10, max 250 caratteri"
    And l'interruttore "Ho diritto all'utilizzo dell'e-service a titolo gratuito" è visibile e impostato su ON
    And l'area di testo "Spiega perché puoi usare l'e-service a titolo gratuito (richiesto)" è visibile e contrassegnata come obbligatoria, con testo di aiuto "Min 10, max 250 caratteri"
    And il segnaposto di tale area è "Indica la base giuridica o il motivo che consente l'accesso gratuito..."