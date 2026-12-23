@comunicazione-orchestratore-io @pagamenti-multipli-io
Feature: invio verso app IO di messaggi di cortesia con più avvisi di pagamento

  Oggi un messaggio di cortesia può portare un solo avviso di pagamento. Con questa funzionalità
  un messaggio può contenerne da 1 a 5, pur continuando a funzionare come prima per chi ne invia
  uno solo con il vecchio campo, in attesa che tutti i sistemi coinvolti si adeguino al nuovo.

  #----- SCENARIO 6: presa in carico e validazione dei messaggi con più avvisi di pagamento -------

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.1] Presa in carico di un messaggio con un solo avviso di pagamento tramite il nuovo campo
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta viene associato un avviso di pagamento tramite il nuovo campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"
    And verifico che in tabella pn-IOConnectorRequests siano salvati tutti gli avvisi di pagamento inviati

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.2] Presa in carico di un messaggio con più avvisi di pagamento distinti
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta vengono associati 3 avvisi di pagamento distinti tramite il campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"
    And verifico che in tabella pn-IOConnectorRequests siano salvati tutti gli avvisi di pagamento inviati

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.3] Il vecchio campo con un solo avviso resta utilizzabile, anche se deprecato
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta viene associato un avviso di pagamento tramite il vecchio campo paymentData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.4] Rifiuto se vecchio e nuovo campo degli avvisi di pagamento vengono usati insieme
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta viene associato un avviso di pagamento tramite il vecchio campo paymentData
    And alla richiesta viene associato anche un avviso di pagamento tramite il nuovo campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "BAD REQUEST"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario Outline: [IO_CONNECTOR_6.1.5] Rifiuto quando il numero di avvisi di pagamento non rispetta i limiti consentiti (<numero_avvisi> avvisi)
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta vengono associati <numero_avvisi> avvisi di pagamento distinti tramite il campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "BAD REQUEST"

    Examples:
      | numero_avvisi |
      | 0              |
      | 6              |

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.6] Rifiuto in presenza di due avvisi duplicati per lo stesso ente creditore
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta vengono associati 2 avvisi di pagamento distinti tramite il campo paymentsData
    And duplico il primo avviso di pagamento della richiesta
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "BAD REQUEST"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.7] Accettazione di due avvisi con lo stesso numero avviso ma enti creditori diversi
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta vengono associati 2 avvisi di pagamento distinti tramite il campo paymentsData
    And duplico il numero avviso del primo avviso di pagamento assegnandolo a un ente creditore diverso
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.8] Rifiuto se un avviso di pagamento supera l'importo massimo consentito al servizio
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta viene associato un avviso di pagamento con importo superiore al massimo consentito al servizio
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "BAD REQUEST"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.9] Rinvio della stessa richiesta con gli stessi avvisi di pagamento non genera duplicati
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta vengono associati 2 avvisi di pagamento distinti tramite il campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "NO CONTENT"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.10] Rinvio della stessa richiesta con avvisi di pagamento diversi viene rifiutato come conflitto
    Given viene generata una richiesta valida per la presa in carico del messaggio
    And alla richiesta vengono associati 2 avvisi di pagamento distinti tramite il campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"
    When modifico gli avvisi di pagamento della request ma non il request Id
    And come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "CONFLICT"

  @comunicazione-orchestratore-io @work-item:QA-20156
  Scenario: [IO_CONNECTOR_6.1.11] Rifiuto a valle dell'intero messaggio se il servizio non ha il permesso di indicare un ente creditore diverso dal proprio
    Given viene generata una richiesta valida con un servizio mittente privo del permesso di indicare un ente creditore diverso dal proprio
    And alla richiesta viene associato un avviso di pagamento con un ente creditore diverso da quello del servizio
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"
    And verifico che su DynamoDB la richiesta evolva nello stato "FAILED_TO_SEND"

  #----- SCENARIO 7: inoltro verso app IO -----------------------------------------------------------

  @comunicazione-orchestratore-io @eventbridge @work-item:QA-20156
  Scenario: [IO_CONNECTOR_7.1.1] Un messaggio con più avvisi di pagamento viene inoltrato correttamente, mantenendo la gestione degli errori a valle
    Given viene generata una richiesta per la presa in carico con markdown che eccede la lunghezza massima consentita
    And alla richiesta vengono associati 2 avvisi di pagamento distinti tramite il campo paymentsData
    When come orchestratore SEND richiedo l'invio del messaggio verso IO
    Then verifico che si ottenga una response di "OK"
    And verifico che su DynamoDB la richiesta evolva nello stato "FAILED_TO_SEND"
    And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 2 minuti dell'evento EventBridge con causale "FAILED_TO_SEND"
