Feature: connettore app IO per invio messaggi di cortesia per comunicazioni bonarie




  # =====================================================================================================================
  # SCENARIO 1 - E2E dalla POST /messages con marker @io:<sequenza> (flag acceso)
  # =====================================================================================================================

  # TODO-PRE: il mock IO deve chiamare il webhook di io-connector firmando con il segreto del servizio IO del
  #  "Comune_Multi", e quel servizio deve avere webhookEnabled=true (altrimenti gli esiti arrivano dal POLLING).
  # TODO: codici details_deliveryDetailCode dei SEND_DIGITAL_MESSAGE_PROGRESS IO (consegna/lettura) ed
  #  elemento di timeline della lettura su IO.

  @ricezione-asincrona-io @work-item:QA-20157
  Scenario: [IO_WEBHOOK_1.1] Consegna e lettura su App IO vengono rilevate via webhook e pubblicate una sola volta
    Given il destinatario è raggiungibile su App IO ma non paga gli avvisi tramite App IO
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
      | details_channel            | IO                |
      | details_deliveryDetailCode | DELIVERED_TO_USER |
    Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
      | details_channel | IO |
      | details_deliveryDetailCode | READ  |
    And si attende che venga prodotto l'elemento "DELIVERED" della notifica bonaria con dettagli
      | details_channel | IO |
    And si attende che venga prodotto l'elemento "WORKFLOW_DONE_REACHED" della notifica bonaria con dettagli
      | details_completionFeedback | READ |
    And io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
    And gli esiti della richiesta IO arrivano dal "WEBHOOK"
    And verifico che su DynamoDB la richiesta evolva nello stato "READ"
    And la richiesta IO ha acquisito gli esiti "DELIVERED_TO_USER,READ"
    And la richiesta IO ha acquisito una sola volta l'esito "DELIVERED_TO_USER"
    And la richiesta IO ha acquisito una sola volta l'esito "READ"
    And tutti gli esiti della richiesta IO sono stati pubblicati all'orchestratore
    # TODO-DEV: confermare che con sorgente WEBHOOK pollingMaxDate non sia valorizzato
    And per la richiesta IO non viene attivato il polling

  # ESTENDERE: "il destinatario è raggiungibile su App IO con la sequenza del mock {string}" + sequenza del mock
  @ricezione-asincrona-io @work-item:QA-20157 @ignore
  Scenario: [IO_WEBHOOK_1.2] La lettura che arriva prima della consegna produce comunque entrambi gli esiti una sola volta
    # read.true genera DELIVERED_TO_USER (se assente) e poi READ; il processed che arriva dopo non va ripubblicato
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_lettura_prima_della_consegna>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con dettagli
      | details_channel | IO |
      | details_deliveryDetailCode | READ  |
    And io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
    And verifico che su DynamoDB la richiesta evolva nello stato "READ"
    And la richiesta IO ha acquisito gli esiti "DELIVERED_TO_USER,READ"
    And la richiesta IO ha acquisito una sola volta l'esito "DELIVERED_TO_USER"
    And tutti gli esiti della richiesta IO sono stati pubblicati all'orchestratore

  # ESTENDERE: sequenza del mock che invia due volte lo stesso evento processed
  @ricezione-asincrona-io @work-item:QA-20157 @ignore
  Scenario: [IO_WEBHOOK_1.3] Un evento di consegna duplicato con lo stesso eventId non genera esiti doppi
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_consegna_duplicata>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con dettagli
      | details_channel | IO |
      | details_deliveryDetailCode | READ  |
    And io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
    And la richiesta IO ha acquisito una sola volta l'esito "DELIVERED_TO_USER"

  # IO_DELIVERY_FAILED non viene notificato: l'orchestratore passa al canale successivo allo scadere del timeout.
  # ESTENDERE: sequenza del mock + campagna con App IO primo canale e timeout breve
  @ricezione-asincrona-io @work-item:QA-20157 @ignore
  Scenario: [IO_WEBHOOK_1.4] Il fallimento del recapito su IO non viene notificato e la bonaria passa al canale successivo
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_recapito_fallito>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA e recapiti EMAIL e PEC nella campagna "<CAMPAGNA_IO_TIMEOUT_BREVE>"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
    And verifico che su DynamoDB la richiesta evolva nello stato "IO_DELIVERY_FAILED"
    And tutti gli esiti della richiesta IO sono stati pubblicati all'orchestratore
    # TODO: l'attesa dello step deve coprire il timeout del primo canale della campagna
    And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE" della notifica bonaria con dettagli
      | details_channel | <canale_successivo> |
    And non è presente l'elemento "DELIVERED" della notifica bonaria con dettagli
      | details_channel | IO |

  # ESTENDERE: sequenze del mock con soli eventi senza esito
  @ricezione-asincrona-io @work-item:QA-20157 @ignore
  Scenario Outline: [IO_WEBHOOK_1.5] Gli eventi di IO senza esito non producono nuovi esiti (<evento>)
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<sequenza>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
    And la richiesta IO resta nello stato "<stato_atteso>"

    Examples:
      | evento                             | sequenza                  | stato_atteso |
      | message.status.accepted            | <seq_accettato>           | SENT_TO_IO   |
      | message.status.throttled           | <seq_throttled>           | SENT_TO_IO   |
      | message.read.false dopo la lettura | <seq_letto_poi_non_letto> | READ         |

  # =====================================================================================================================
  # SCENARIO 2 - Pagamento: con il webhook App IO non comunica più il pagamento, che arriva solo da pagoPA (E2E)
  # =====================================================================================================================
  # TODO-DEV: con il webhook, la sequenza OK_READ_THEN_PAID produce solo consegna e lettura?
  # TODO-OPEN: destino di PAYMENT_EVENTS_RACE_02_*

  Rule: Con il webhook attivo il pagamento di una bonaria inviata su App IO arriva solo da pagoPA

    # Versione con webhook di PAYMENT_EVENTS_BASIC_01_7_A (PaymentEvents.feature): IO non ha un evento di pagamento,
    # quindi il pagamento fatto su App IO arriva a SEND solo da pagoPA.
    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.1] Il pagamento effettuato su App IO conclude il workflow della bonaria tramite pagoPA e non viene comunicato da App IO
      Given la campagna "FattOrd" del "Comune_Multi" conclude il workflow al pagamento
      And il destinatario paga gli avvisi anche tramite App IO
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      And la comunicazione bonaria è stata inviata sul primo canale
      # Subito dopo l'invio: la lettura del mock chiuderebbe il workflow prima del pagamento
      When pagoPA comunica il pagamento dell'avviso
      Then SEND registra il pagamento pagoPA nella timeline della notifica
      And la comunicazione bonaria risulta pagata
      And l'elemento PAYMENT della comunicazione bonaria è stato scritto dal pagamento comunicato da "pagoPA"
      And il workflow della comunicazione bonaria si interrompe al pagamento senza proseguire sugli altri canali
      # TODO-DEV: valore di details_completionFeedback quando il workflow è chiuso dal pagamento pagoPA; va verificato su
      #  WORKFLOW_DONE_REACHED, altrimenti lo scenario passa anche se a chiudere il workflow è la lettura (READ)
      # Gli esiti IO continuano ad arrivare dal webhook, senza PAID
      And io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
      And gli esiti della richiesta IO arrivano dal "WEBHOOK"
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      And la richiesta IO ha acquisito gli esiti "DELIVERED_TO_USER,READ"
      And la richiesta IO resta nello stato "READ"
      And nella timeline della comunicazione bonaria è presente un solo elemento "PAYMENT"
      And non è presente l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_deliveryDetailCode | PAID |

  Rule: Con il flag spento il pagamento da App IO continua ad arrivare dal polling (regressione e drain)

    # TODO-PRE: ente con servizio IO a webhookEnabled=false. È l'attuale BASIC_01_7_A, da tenere fino al WI 5.
    @ricezione-asincrona-io @work-item:QA-20157 @ignore
    Scenario: [IO_WEBHOOK_2.2] A flag spento il pagamento da App IO conclude il workflow della bonaria se la campagna lo prevede
      Given la campagna "<campagna_ente_flag_spento>" del "<ente_flag_spento>" conclude il workflow al pagamento
      And il destinatario paga gli avvisi anche tramite App IO
      And il "<ente_flag_spento>" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "<campagna_ente_flag_spento>"
      When App IO comunica il pagamento dell'avviso
      Then App IO ha comunicato il pagamento dell'avviso
      And io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "<ente_flag_spento>"
      And gli esiti della richiesta IO arrivano dal "POLLING"
      And l'elemento PAYMENT della comunicazione bonaria è stato scritto dal pagamento comunicato da "App IO"
      And il workflow della comunicazione bonaria si interrompe al pagamento senza proseguire sugli altri canali

    # ESTENDERE: oggi lo step si aspetta un canale App IO e uno pagoPA
    @ricezione-asincrona-io @work-item:QA-20157 @ignore
    Scenario: [IO_WEBHOOK_2.3] Lo stesso pagamento comunicato due volte da pagoPA chiude la bonaria una sola volta
      Given la campagna "FattOrd" del "Comune_Multi" conclude il workflow al pagamento
      And il destinatario è raggiungibile su App IO ma non paga gli avvisi tramite App IO
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      And la comunicazione bonaria è stata inviata sul primo canale
      When il pagamento dell'avviso viene comunicato prima da "pagoPA" e poi da "pagoPA"
      Then SEND registra il pagamento pagoPA nella timeline della notifica
      And nella timeline della comunicazione bonaria è presente un solo elemento "PAYMENT"
      And nella timeline della comunicazione bonaria è presente un solo elemento "WORKFLOW_DONE_REACHED"
      And il workflow della comunicazione bonaria si interrompe al pagamento senza proseguire sugli altri canali





         # NUOVO: sequenza del mock con processed e read.true ad afterSeconds 0 (push prima del salvataggio di ioMessageId)
    #@ricezione-asincrona-io  @ignore
    Scenario: [IO_WEBHOOK_1.6] Gli eventi che arrivano prima della correlazione con la richiesta non vanno persi
      Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_eventi_immediati>"
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
      And gli esiti della richiesta IO arrivano dal "WEBHOOK"
      And la richiesta IO ha acquisito gli esiti "DELIVERED_TO_USER,READ"
      And tutti gli esiti della richiesta IO sono stati pubblicati all'orchestratore
      And nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" con dettagli
        | details_responseStatus | OK |
        | details_channel        | IO |

  # NUOVO: sequenza del mock con processed e read.true allo stesso afterSeconds (elaborazione concorrente)
    #@ricezione-asincrona-io @ignore
    Scenario: [IO_WEBHOOK_1.7] Consegna e lettura simultanee producono ciascun esito una sola volta senza regressioni di stato
      Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_consegna_e_lettura_simultanee>"
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "Comune_Multi"
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      And la richiesta IO ha acquisito una sola volta l'esito "DELIVERED_TO_USER"
      And la richiesta IO ha acquisito una sola volta l'esito "READ"
      And tutti gli esiti della richiesta IO sono stati pubblicati all'orchestratore
      And la richiesta IO resta nello stato "READ"
      And nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" con dettagli
        | details_responseStatus | OK |
        | details_channel        | IO |

  # NUOVO: ente con servizio IO a webhookEnabled=false ma segreto caricato, e mock che invia comunque gli eventi al webhook
    #@ricezione-asincrona-io @ignore
    Scenario: [IO_WEBHOOK_2.4] Durante il drain gli eventi webhook di una richiesta in polling vengono ignorati e gli esiti non si duplicano
      Given il destinatario è raggiungibile su App IO ma non paga gli avvisi tramite App IO
      And il "<ente_flag_spento>" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "<campagna_ente_flag_spento>"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then io-connector ha registrato la richiesta di invio su App IO della comunicazione bonaria del "<ente_flag_spento>"
      And gli esiti della richiesta IO arrivano dal "POLLING"
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      And la richiesta IO ha acquisito una sola volta l'esito "DELIVERED_TO_USER"
      And la richiesta IO ha acquisito una sola volta l'esito "READ"
      And nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" con dettagli
        | details_responseStatus | OK |
        | details_channel        | IO |














 #----- SCENARIO 3 -------------------------------------

    @comunicazione-orchestratore-io
    Scenario: [IO_CONNECTOR_3.1.1] Richiesta valida presa in carico messaggio di cortesia verso app IO
      Given viene generata una richiesta valida per la presa in carico del messaggio
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      Then verifico che la risposta contenga tutti i campi obbligatori valorizzati
      Then verifico che in tabella pn-IOConnectorRequests esista un record per requestId

    @comunicazione-orchestratore-io
    Scenario: [IO_CONNECTOR_3.1.2] Richiesta valida presa in carico inviata due volte
      Given viene generata una richiesta valida per la presa in carico del messaggio
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "NO CONTENT"

    @comunicazione-orchestratore-io
    Scenario: [IO_CONNECTOR_3.1.3] Richiesta valida presa in carico inviata nuovamente con body diverso
      Given viene generata una richiesta valida per la presa in carico del messaggio
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      When modifico il payload della request ma non il request Id
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "CONFLICT"

    @comunicazione-orchestratore-io
    Scenario Outline: [IO_CONNECTOR_3.1.4] Richiesta non valida presa in carico
      Given viene generata una richiesta valida per la presa in carico del messaggio
      And sostituisco un valore non valido nel campo "<field>"
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "BAD REQUEST"
      Examples:
        | field          |
        | requestId      |
        | recipientTaxId |
        | subject        |
        | markdown       |
        | TUTTI          |

    @comunicazione-orchestratore-io @eventbridge
    Scenario: [IO_CONNECTOR_3.1.5] Errore di validazione a valle lato IO e pubblicazione evento su EventBridge
      Given viene generata una richiesta per la presa in carico con markdown che eccede la lunghezza massima consentita
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che su DynamoDB la richiesta evolva nello stato "FAILED_TO_SEND"
      And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 2 minuti dell'evento EventBridge con causale "FAILED_TO_SEND"

    @comunicazione-orchestratore-io @multi-service
    Scenario: [IO_CONNECTOR_3.1.6] Invio messaggio con nuovo serviceId censito nel secret e presenza di allegati
      Given viene generata una richiesta valida con senderServiceId: "02NEWSERVICEIDBONARIE0001"
      And alla richiesta viene associato un allegato PDF valido
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che in tabella pn-IOConnectorRequests esista un record per requestId con il senderServiceId "02NEWSERVICEIDBONARIE0001"

    @comunicazione-orchestratore-io @multi-service
    Scenario: [IO_CONNECTOR_3.1.7] Rifiuto invio messaggio con serviceId non censito nel secret
      Given viene generata una richiesta valida con senderServiceId: "SERVICE_NOT_CONFIGURED"
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che su DynamoDB la richiesta evolva nello stato "FAILED_TO_SEND"



  #----- SCENARIO 4 --------------------------------------

    @comunicazione-orchestratore-io
    Scenario: [IO_CONNECTOR_4.1.1] Verifica raggiungibilità profilo IO da orchestratore con utente censito su IO
      Given come orchestratore SEND tento la verifica raggiungibilità profilo con senderServiceId valido e CF destinatario: "PF-ef4f3181-c2a9-4924-9307-d107af8f0c34"
      Then verifico che si ottenga una response di "OK"
      Then verifico che la response contenga l'informazione sulla raggiungibilità del profilo

    @comunicazione-orchestratore-io
    Scenario Outline: [IO_CONNECTOR_4.1.2] Verifica raggiungibilità profilo IO da orchestratore con request malformata
      Given come orchestratore SEND tento la verifica raggiungibilità profilo con senderServiceId: "<senderServiceId>" e recipientTaxId: "<recipientTaxId>"
      Then verifico che si ottenga una response di "BAD REQUEST"
      Examples:
        | senderServiceId | recipientTaxId |
        | $NULL           | $NULL          |
        | $EMPTY          | $NULL          |
        | $NULL           | $EMPTY         |
        | $EMPTY          | $EMPTY         |



  #----- SCENARIO 5 --------------------------------

    @comunicazione-orchestratore-io
    Scenario: [IO_CONNECTOR_5.1.1] Recupero dettagli messaggio di cortesia per comunicazione bonaria da app IO OK
      Given come app IO tento il recupero dettagli messaggio con requestID valido e CF destinatario: "PF-ef4f3181-c2a9-4924-9307-d107af8f0c34"
      Then verifico che si ottenga una response di "OK"
      Then verifico che la lista dettagli allegati sia non vuota

    @comunicazione-orchestratore-io
    Scenario: [IO_CONNECTOR_5.1.2] Recupero dettagli messaggio di cortesia da app IO con CF destinatario errato
      Given come app IO tento il recupero dettagli messaggio con requestID valido e CF destinatario: "non-valid-taxId"
      Then verifico che si ottenga una response di "NOT FOUND"

    @comunicazione-orchestratore-io
    Scenario Outline: [IO_CONNECTOR_5.1.3] Recupero dettagli messaggio di cortesia da app IO con request malformata
      Given come app IO tento il recupero dettagli messaggio con requestID: "<requestId>" e CF destinatario: "<recipientTaxId>"
      Then verifico che si ottenga una response di "BAD REQUEST"
      Examples:
        | requestId                           | recipientTaxId                          |
        | $NULL                               | $NULL                                   |
        | $NULL                               | PF-36b40f4c-f792-40ca-9c52-a94a32b5fc28 |
        | TEST-POLLING_REQ-20260603-PAYMENT_2 | $NULL                                   |
        | $NULL                               | $EMPTY                                  |
        | $EMPTY                              | $NULL                                   |

    @comunicazione-orchestratore-io @multi-service @attachments
    Scenario: [IO_CONNECTOR_5.1.4] Recupero dettagli e apertura allegato da app IO per messaggio con nuovo serviceId
      Given come app IO tento il recupero dettagli del messaggio inviato con nuovo serviceId e CF destinatario: "PF-ef4f3181-c2a9-4924-9307-d107af8f0c34"
      Then verifico che si ottenga una response di "OK"
      And verifico che la lista dettagli allegati sia non vuota
      And verifico che il link dell'allegato permetta il download del documento PDF


