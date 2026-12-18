Feature: connettore app IO per invio messaggi di cortesia per comunicazioni bonarie




# =====================================================================================================================
# SCENARIO 1 - E2E dalla POST /messages con marker @io:<sequenza> (flag acceso)
# =====================================================================================================================

  @ricezione-asincrona-io @work-item:QA-20157
  Scenario: [IO_WEBHOOK_1.1] Consegna e lettura su App IO vengono rilevate via webhook e pubblicate una sola volta
    Given il destinatario è raggiungibile su App IO ma non paga gli avvisi tramite App IO
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
      | details_channel | IO |
    And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" della notifica bonaria con dettagli
      | details_responseStatus | OK |
      | details_channel        | IO |
      # ESTENDERE: singleInformalTimelineElement filtrando anche per details_deliveryDetailCode
    And nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con dettagli
      | details_deliveryDetailCode |  |
      # NUOVO: dipende dal TODO-DEV sul requestId
    And recupero da pn-IOConnectorRequests la richiesta IO della comunicazione bonaria
      # ESTENDERE: come verifyRequestEvolvesToStatusInDynamoDB, su un attributo qualsiasi e con il requestId dal contesto
    And verifico che su Dynamo la richiesta abbia l'attributo "outcomeSource" con valore "WEBHOOK"
      # ESTENDERE: verifyRequestEvolvesToStatusInDynamoDB con il requestId dal contesto
    And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      # NUOVO: per la richiesta non viene accodato il polling (segnale da concordare con DEV)
    #And verifico che per la richiesta non venga accodato alcun polling verso IO

  @ricezione-asincrona-io @work-item:QA-20157
  Scenario: [IO_WEBHOOK_1.2] La lettura che arriva prima della consegna produce comunque entrambi gli esiti una sola volta
      # read.true genera DELIVERED_TO_USER (se assente) e poi READ; il processed che arriva dopo non va ripubblicato
      # ESTENDERE: recipientReachableOnAppIoWithoutPayment con la sequenza come parametro
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_lettura_prima_della_consegna>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
      | details_channel | IO |
    And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" della notifica bonaria con dettagli
      | details_responseStatus | OK |
      | details_channel        | IO |
    And nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con dettagli
      | details_deliveryDetailCode |  |

  @ricezione-asincrona-io @work-item:QA-20157
  Scenario: [IO_WEBHOOK_1.3] Un evento di consegna duplicato con lo stesso eventId non genera esiti doppi
      # ESTENDERE: sequenza del mock che invia due volte lo stesso evento processed
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_consegna_duplicata>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
    When la comunicazione bonaria è stata inviata sul primo canale
    Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
      | details_channel | IO |
      # ESTENDERE: la finestra di osservazione (side-effect window) deve coprire il secondo invio del mock
    And nella timeline della notifica bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con dettagli
      | details_deliveryDetailCode |  |

  @ricezione-asincrona-io @work-item:QA-20157
  Scenario: [IO_WEBHOOK_1.4] Il fallimento del recapito su IO non viene notificato e la bonaria passa al canale successivo
      # ESTENDERE
    Given il destinatario è raggiungibile su App IO con la sequenza del mock "<seq_recapito_fallito>"
    And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA e recapiti EMAIL e PEC nella campagna "<CAMPAGNA_IO_TIMEOUT_BREVE>"
    When la comunicazione bonaria è stata inviata sul primo canale
    And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" della notifica bonaria con dettagli
      | details_responseStatus | KO |
      | details_channel        | IO |
      # NUOVO
    And recupero da pn-IOConnectorRequests la richiesta IO della comunicazione bonaria
      # ESTENDERE: requestId dal contesto
    And verifico che su Dynamo la richiesta evolva nello stato "IO_DELIVERY_FAILED"

  Rule: A livello io-connector gli esiti vengono acquisiti su Dynamo e pubblicati su EventBridge una sola volta

    # Supporto all'E2E: si parte da sendmessage con IUN fittizio, il requestId lo genera il test e DynamoDB e i log di
    # EventBridge sono interrogabili subito. Se il TODO-DEV sul requestId viene risolto, 1.5 si può togliere.
    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_1.5] Consegna e lettura vengono acquisite su DynamoDB e pubblicate una sola volta su EventBridge
      # ESTENDERE: createValidRequestWithSenderServiceId + " @io:<seq>" nel subject
      Given viene generata una richiesta valida con senderServiceId "<SERVICE_ID_WEBHOOK_ON>" e sequenza del mock "OK_READ"
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      # ESTENDERE
      And verifico che su Dynamo la richiesta abbia l'attributo "outcomeSource" con valore "WEBHOOK"
      And verifico che su Dynamo la richiesta evolva nello stato "READ"
      # NUOVO: attributo reachedTypes
      And verifico che su Dynamo la richiesta abbia raggiunto gli stati "DELIVERED_TO_USER,READ"
      # NUOVO: attributo pendingTypes vuoto o assente
      And verifico che su Dynamo la richiesta non abbia stati in attesa di pubblicazione
      # ESTENDERE: verifyEventBridgeLog con conteggio esatto
      And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti di un solo evento EventBridge con causale "DELIVERED_TO_USER"
      # ESTENDERE
      And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti di un solo evento EventBridge con causale "READ"

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario Outline: [IO_WEBHOOK_1.6] Gli eventi di IO senza esito non producono pubblicazioni (<evento>)
      # ESTENDERE
      Given viene generata una richiesta valida con senderServiceId "<SERVICE_ID_WEBHOOK_ON>" e sequenza del mock "<sequenza>"
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      # NUOVO: lo stato resta quello atteso per tutta la finestra di osservazione
      And verifico che su DynamoDB la richiesta resti nello stato "<stato_atteso>" per 2 minuti
      # ESTENDERE: verifyEventBridgeLog in negativo
      And verifico l'assenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti dell'evento EventBridge con causale "<causale_assente>"

      Examples:
        | evento                             | sequenza                  | stato_atteso | causale_assente   |
        | message.status.accepted            | <seq_accettato>           | SENT_TO_IO   | DELIVERED_TO_USER |
        | message.status.throttled           | <seq_throttled>           | SENT_TO_IO   | DELIVERED_TO_USER |
        | message.read.false dopo la lettura | <seq_letto_poi_non_letto> | READ         | DELIVERED_TO_USER |

  # =====================================================================================================================
  # SCENARIO 2 - Pagamento: con il webhook App IO non comunica più il pagamento, che arriva solo da pagoPA (E2E)
  # =====================================================================================================================
  #
  # Obiettivo (SRS, WI 2.4): con il webhook io-connector non rileva più il pagamento da IO (nessun evento IO produce
  # PAID); il pagamento arriva solo da pagoPA. Durante la transizione le richieste ancora in polling possono comunicarlo.
  # TODO-DEV: con il webhook, la sequenza OK_READ_THEN_PAID produce solo consegna e lettura? (il mock non può inviare un
  # evento di pagamento, perché IO non lo prevede)
  # TODO-OPEN: destino di PAYMENT_EVENTS_RACE_02_* (rimuovere, riscrivere come 2.3, o tenere solo per il polling)

  Rule: Con il webhook attivo il pagamento di una bonaria inviata su App IO arriva solo da pagoPA

    # Sostituisce PAYMENT_EVENTS_BASIC_01_7_A in PaymentEvents.feature
    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [PAYMENT_EVENTS_BASIC_01_7_A] Il pagamento pagoPA conclude il workflow della bonaria inviata su App IO se la campagna lo prevede
      Given la campagna "FattOrd" del "Comune_Multi" conclude il workflow al pagamento
      And il destinatario paga gli avvisi anche tramite App IO
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      And la comunicazione bonaria è stata inviata sul primo canale
      Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_channel            | IO |
      And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" della notifica bonaria con dettagli
        | details_responseStatus | OK    |
        | details_channel        | IO |
      When pagoPA comunica il pagamento dell'avviso
      Then SEND registra il pagamento pagoPA nella timeline della notifica
      And la comunicazione bonaria risulta pagata
      And la comunicazione bonaria riporta la data di pagamento comunicata da pagoPA
      # CORREGGERE: informalPaymentWrittenBy, anche Kafka scrive il canale "IO"
      And l'elemento PAYMENT della comunicazione bonaria è stato scritto dal pagamento comunicato da "pagoPA"
      And il workflow della comunicazione bonaria si interrompe al pagamento senza proseguire sugli altri canali

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.1] Senza pagamento pagoPA la bonaria letta su App IO non risulta pagata anche se il destinatario paga su App IO
      Given la campagna "FattOrd" del "Comune_Multi" conclude il workflow al pagamento
      And il destinatario paga gli avvisi anche tramite App IO
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_channel            | IO |
      And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_FEEDBACK" della notifica bonaria con dettagli
        | details_responseStatus | OK    |
        | details_channel        | IO |
      #da rivedere
      And la comunicazione bonaria resta nello stato "<stato_non_pagato>"

  Rule: Con il flag spento il pagamento da App IO continua ad arrivare dal polling (regressione e drain)

    # Richiede un servizio IO del mittente con webhookEnabled=false (altro ente o flag spento: TODO-PRE).
    # È l'attuale PAYMENT_EVENTS_BASIC_01_7_A, da tenere finché esistono richieste in polling (fino al WI 5).
    #@ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.2] A flag spento il pagamento da App IO conclude il workflow della bonaria se la campagna lo prevede
      # NUOVO: precondizione sul flag del servizio IO del mittente (lettura del parametro SSM)

      And il destinatario paga gli avvisi anche tramite App IO
      And il "<ente_flag_spento>" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "<campagna_ente_flag_spento>"
      When App IO comunica il pagamento dell'avviso
      Then App IO ha comunicato il pagamento dell'avviso
      And l'elemento PAYMENT della comunicazione bonaria è stato scritto dal pagamento comunicato da "App IO"
      And il workflow della comunicazione bonaria si interrompe al pagamento senza proseguire sugli altri canali

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.3] Lo stesso pagamento comunicato due volte da pagoPA chiude la bonaria una sola volta
      Given la campagna "FattOrd" del "Comune_Multi" conclude il workflow al pagamento
      And il destinatario è raggiungibile su App IO ma non paga gli avvisi tramite App IO
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "FattOrd"
      And la comunicazione bonaria è stata inviata sul primo canale
      # ESTENDERE: oggi lo step si aspetta un canale App IO e uno pagoPA
      When il pagamento dell'avviso viene comunicato prima da "pagoPA" e poi da "pagoPA"
      Then SEND registra il pagamento pagoPA nella timeline della notifica
      And nella timeline della comunicazione bonaria è presente un solo elemento "PAYMENT"
      And nella timeline della comunicazione bonaria è presente un solo elemento "WORKFLOW_DONE_REACHED"
      And il workflow della comunicazione bonaria si interrompe al pagamento senza proseguire sugli altri canali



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


