Feature: connettore app IO per invio messaggi di cortesia per comunicazioni bonarie




# =====================================================================================================================
  # SCENARIO 1 - E2E dalla POST /messages con marker @io:<sequenza> (flag acceso)
  # =====================================================================================================================


  Rule: Con il webhook attivo consegna, lettura e fallimento arrivano dagli eventi di IO fino alla timeline della bonaria

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_1.1] Consegna e lettura su App IO arrivano via webhook e compaiono una sola volta nella timeline della bonaria
      Given il destinatario è raggiungibile su App IO
          #IO con la sequenza del mock "<seq_consegna_lettura>"
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "<CAMPAGNA_IO>"
       # ESTENDERE: recipientReachableOnAppIoWithoutPayment con sequenza parametrica
      When la comunicazione bonaria è stata inviata sul primo canale
      Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_deliveryDetailCode | DELIVERED_TO_USER |
      And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_deliveryDetailCode | READ |
      And nella timeline della comunicazione bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con codice "DELIVERED_TO_USER"
      # ESTENDERE: conteggio per deliveryDetailCode
      And nella timeline della comunicazione bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con codice "READ"
          # ESTENDERE
      And recupero da pn-IOConnectorRequests la richiesta IO della comunicazione bonaria
             # NUOVO: dipende dal TODO t sul requestId
      And verifico che su DynamoDB la richiesta abbia l'attributo "outcomeSource" con valore "WEBHOOK"
             # ESTENDERE: come verifyRequestEvolvesToStatusInDynamoDB su un attributo qualsiasi
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
             # riuso, dopo il TODO-IMPL sul requestId
      And verifico che su DynamoDB la richiesta abbia raggiunto gli stati "DELIVERED_TO_USER,READ"
             # NUOVO: attributo reachedTypes
      And verifico che su DynamoDB la richiesta non abbia stati in attesa di pubblicazione
             # NUOVO: pendingTypes vuoto o assente
      And verifico che per la richiesta non venga accodato alcun polling verso IO
             # NUOVO: segnale da concordare con DEV
      And la data degli esiti in timeline coincide con la data degli eventi IO registrata su DynamoDB
           # NUOVO: eventTimestamp = occurredAt

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_1.2] La lettura che arriva prima della consegna produce comunque entrambi gli esiti una sola volta
      # read.true genera DELIVERED_TO_USER (se assente) e poi READ; il processed che arriva dopo non deve essere pubblicato
      Given il destinatario è raggiungibile su App IO
          #con la sequenza del mock "<seq_lettura_prima_della_consegna>"
             # ESTENDERE
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "<CAMPAGNA_IO>"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_deliveryDetailCode | READ |
      And si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli
        | details_deliveryDetailCode | DELIVERED_TO_USER |
      And nella timeline della comunicazione bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con codice "DELIVERED_TO_USER"
             # ESTENDERE
      And nella timeline della comunicazione bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con codice "READ"
             # ESTENDERE
      And recupero da pn-IOConnectorRequests la richiesta IO della comunicazione bonaria
             # NUOVO
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      And verifico che su DynamoDB la richiesta abbia raggiunto gli stati "DELIVERED_TO_USER,READ"
           # NUOVO

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario Outline: [IO_WEBHOOK_1.3] Un evento di consegna ripetuto non genera esiti doppi (<caso>)
      # La deduplica è per tipo di stato, non per eventId: anche lo stesso tipo con eventId diverso non va ripubblicato
      Given il destinatario è raggiungibile su App IO
          #con la sequenza del mock "<sequenza>"
             # ESTENDERE
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA nella campagna "<CAMPAGNA_IO>"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria con dettagli:
        | details_deliveryDetailCode | DELIVERED_TO_USER |
      And nella timeline della comunicazione bonaria è presente un solo elemento "SEND_DIGITAL_MESSAGE_PROGRESS" con codice "DELIVERED_TO_USER"
             # ESTENDERE: da verificare dopo un'attesa che copra il secondo invio del mock
      And recupero da pn-IOConnectorRequests la richiesta IO della comunicazione bonaria
             # NUOVO
      And verifico che su DynamoDB la richiesta abbia un solo evento "DELIVERED_TO_USER" nello storico
             # NUOVO: eventList e reachedTypes

      Examples:
        # la seconda riga è @da-confermare: solo se il mock sa generare lo stesso tipo con eventId diverso
        | caso                         | sequenza                 |
        | stesso eventId               | <seq_consegna_duplicata> |
        | eventId diverso, stesso tipo | <seq_consegna_ripetuta>  |

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_1.4] Il fallimento del recapito su IO non viene notificato e la bonaria passa al canale successivo
      # La campagna deve avere App IO come primo canale con timeout breve e un canale successivo.
      # L'attesa del canale successivo va calcolata sul timeout del primo canale (già nel contesto di PaymentEventsSetupSteps).
      Given il destinatario è raggiungibile su App IO
          #con la sequenza del mock "<seq_recapito_fallito>"
             # ESTENDERE
      And il "Comune_Multi" ha inviato una comunicazione bonaria con avviso pagoPA e recapiti EMAIL e PEC nella campagna "<CAMPAGNA_IO_TIMEOUT_BREVE>"
      When la comunicazione bonaria è stata inviata sul primo canale
      Then recupero da pn-IOConnectorRequests la richiesta IO della comunicazione bonaria
             # NUOVO
      And verifico che su DynamoDB la richiesta evolva nello stato "IO_DELIVERY_FAILED"
      And verifico che su DynamoDB la richiesta non abbia stati in attesa di pubblicazione
             # NUOVO
      And allo scadere del timeout del primo canale si attende che venga prodotto l'elemento "SEND_DIGITAL_MESSAGE" della notifica bonaria con dettagli:
               # ESTENDERE: attesa pari al timeout del primo canale
        | details_digitalAddress_address | <indirizzo_canale_successivo> |
      And non è presente l'elemento "SEND_DIGITAL_MESSAGE_PROGRESS" della notifica bonaria   # nessun esito IO notificato (verifica dopo il passaggio al canale successivo)

  # =====================================================================================================================
  # SCENARIO 2 - Livello io-connector: verifiche di dettaglio su DynamoDB ed EventBridge
  # =====================================================================================================================


  Rule: Il consumer acquisisce, deduplica e pubblica gli esiti indipendentemente dall'ordine di arrivo

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.1] Consegna e lettura vengono acquisite su DynamoDB e pubblicate una sola volta su EventBridge
      Given viene generata una richiesta valida con senderServiceId "<SERVICE_ID_WEBHOOK_ON>" e sequenza del mock "<seq_consegna_lettura>"
             # ESTENDERE: createValidRequestWithSenderServiceId + " @io:<seq>" nel subject
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che su DynamoDB la richiesta abbia l'attributo "outcomeSource" con valore "WEBHOOK"
             # ESTENDERE
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      And verifico che su DynamoDB la richiesta abbia raggiunto gli stati "DELIVERED_TO_USER,READ"
             # NUOVO
      And verifico che su DynamoDB la richiesta non abbia stati in attesa di pubblicazione
             # NUOVO
      And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti di un solo evento EventBridge con causale "DELIVERED_TO_USER"
             # ESTENDERE: verifyEventBridgeLog con conteggio esatto
      And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti di un solo evento EventBridge con causale "READ"
           # ESTENDERE

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.2] Il fallimento del recapito viene salvato ma non pubblicato su EventBridge
      Given viene generata una richiesta valida con senderServiceId "<SERVICE_ID_WEBHOOK_ON>" e sequenza del mock "<seq_recapito_fallito>"
             # ESTENDERE
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che su DynamoDB la richiesta evolva nello stato "IO_DELIVERY_FAILED"
      And verifico che su DynamoDB la richiesta non abbia stati in attesa di pubblicazione
             # NUOVO
      And verifico l'assenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti dell'evento EventBridge con causale "IO_DELIVERY_FAILED"
           # ESTENDERE: verifyEventBridgeLog in negativo

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario: [IO_WEBHOOK_2.3] Una notifica di messaggio non letto dopo la lettura non fa tornare indietro lo stato
      Given viene generata una richiesta valida con senderServiceId "<SERVICE_ID_WEBHOOK_ON>" e sequenza del mock "<seq_letto_poi_non_letto>"
             # ESTENDERE
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che su DynamoDB la richiesta evolva nello stato "READ"
      And verifico che su DynamoDB la richiesta resti nello stato "READ" per 2 minuti
             # NUOVO
      And verifico la presenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti di un solo evento EventBridge con causale "READ"
           # ESTENDERE

    @ricezione-asincrona-io @work-item:QA-20157
    Scenario Outline: [IO_WEBHOOK_2.4] Gli eventi transitori di IO non producono esiti (<evento>)
      Given viene generata una richiesta valida con senderServiceId "<SERVICE_ID_WEBHOOK_ON>" e sequenza del mock "<sequenza>"
             # ESTENDERE
      When come orchestratore SEND richiedo l'invio del messaggio verso IO
      Then verifico che si ottenga una response di "OK"
      And verifico che su DynamoDB la richiesta non abbia raggiunto alcuno stato di esito
             # NUOVO: reachedTypes vuoto dopo un'attesa fissa
      And verifico l'assenza nei log di "/aws/ecs/pn-io-connector" negli ultimi 5 minuti dell'evento EventBridge con causale "DELIVERED_TO_USER"
             # ESTENDERE

      Examples:
        | evento                   | sequenza        |
        | message.status.accepted  | <seq_accettato> |
        | message.status.throttled | <seq_throttled> |




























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


