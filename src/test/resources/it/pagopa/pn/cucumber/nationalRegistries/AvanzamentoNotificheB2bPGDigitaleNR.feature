Feature: avanzamento b2b notifica  digitale PG con chiamata a National Registry (INAD-IPA-INIPEC)

#  inipec
#  retrieved digital address from INIPEC for correlationId: NATIONAL_REGISTRY_CALL.IUN_KZKQ-MKQD-TULZ-202612-K-1.RECINDEX_0.DELIVERYMODE_DIGITAL.CONTACTPHASE_CHOOSE_DELIVERY.ATTEMPT_0
#  IniPEC - correlationId NATIONAL_REGISTRY_CALL.IUN_KZKQ-MKQD-TULZ-202612-K-1.RECINDEX_0.DELIVERYMODE_DIGITAL.CONTACTPHASE_CHOOSE_DELIVERY.ATTEMPT_0 - statoImpresa is null - pec found: 1, valid pec: 1



  @mockNR @liberiProfessionisti # scenario 11
  Scenario: [B2B_TIMELINE_RECAPITI_PG_3] Invio Notifica multi destinatario a PG con recupero del domicilio digitale per entrambi i destinatari
  IPA KO per entrambi - INIPEC OK per il destinatario 0 - INAD ok per il destinatario 1 - Mock
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di palermo           |
    And destinatario
      | taxId           | 05370920653 |
      | digitalDomicile | NULL        |
      | recipientType   | PG          |
    And destinatario
      | taxId           | 70472431207 |
      | digitalDomicile | NULL        |
      | recipientType   | PG          |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    # Nota: Modificato l'ordine degli step: prima leggeva per utente 1 e 0, e poi controllava la presenza del DigitalAddress per 0 e 1
    # Poiché la lettura dell'elemento di timeline sovrascrive il valore di timelineElement, lo step era destinato a fallire
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW" per l'utente 0
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry per l utente 0
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW" per l'utente 1
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry per l utente 1
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true                                             |
      | details                      | NOT_NULL                                         |
      | details_responseStatus       | OK                                               |
      | details_sendingReceipts      | [{"id": null, "system": null}]                   |
      | details_digitalAddress       | {"address": "05370920653@pec.it", "type": "PEC"} |
      | details_recIndex             | 0                                                |
      | details_digitalAddressSource | GENERAL                                          |
      | details_sentAttemptMade      | 0                                                |
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true                                             |
      | details                      | NOT_NULL                                         |
      | details_responseStatus       | OK                                               |
      | details_sendingReceipts      | [{"id": null, "system": null}]                   |
      | details_digitalAddress       | {"address": "70472431207@pec.it", "type": "PEC"} |
      | details_recIndex             | 1                                                |
      | details_digitalAddressSource | GENERAL                                          |
      | details_sentAttemptMade      | 0                                                |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INIPEC   |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 1
      | registry | nextRegistry |
      | INIPEC   | INAD         |

#     duplicato di [B2B_TIMELINE_7597_2_5]
#  @dev @workflowDigitale @testLite @liberiProfessionisti @mockNR #scenario 9
#  Scenario: [B2B_TIMELINE_7915_1] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA Trovato - Mock
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | taxId           | 29527800386      |
#      | digitalDomicile | NULL             |
#      | recipientType   | PG               |
#    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
#    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
#    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
#      | loadTimeline                 | true                                              |
#      | details                      | NOT_NULL                                          |
#      | details_responseStatus       | OK                                                |
#      | details_sendingReceipts      | [{"id": null, "system": null}]                    |
#      | details_digitalAddress       | {"address": "mock@pec.interno.it", "type": "PEC"} |
#      | details_recIndex             | 0                                                 |
#      | details_digitalAddressSource | GENERAL                                           |
#      | details_sentAttemptMade      | 0                                                 |
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
#    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
#      | iun | auto                               |
#      | log | retrieved digital address from IPA |


#    duplicato di B2B_TIMELINE_RECAPITI_PG_4
#  @dev @workflowDigitale @testLite @mockNR #da rimuovere una volta che abbiamo liberi professionisti con feature flag a true
#  Scenario: [B2B_TIMELINE_7915_2] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA KO - INIPEC OK
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | taxId           | 05370920653      |
#      | digitalDomicile | NULL             |
#      | recipientType   | PG               |
#    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
#    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
#    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
#      | loadTimeline                 | true     |
#      | details                      | NOT_NULL |
#      | details_digitalAddressSource | GENERAL  |
#      | details_responseStatus       | OK       |
#      | details_recIndex             | 0        |
#      | details_sentAttemptMade      | 0        |
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
#    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
#      | iun | auto                               |
#      | log | retrieved digital address from IPA |

  @liberiProfessionisti @mockNR #scenario 7
  Scenario: [B2B_TIMELINE_RECAPITI_PG_4] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA KO - INAD NON CONFORME AI VINCOLI PG - INIPEC OK
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | 00883601007      |
      | digitalDomicile | NULL             |
      | recipientType   | PG               |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true                                             |
      | details                      | NOT_NULL                                         |
      | details_responseStatus       | OK                                               |
      | details_sendingReceipts      | [{"id": null, "system": null}]                   |
      | details_digitalAddress       | {"address": "85001990176@pec.it", "type": "PEC"} |
      | details_recIndex             | 0                                                |
      | details_digitalAddressSource | GENERAL                                          |
      | details_sentAttemptMade      | 0                                                |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
#    si controlla che venga controllato il registro INIPEC
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INIPEC   |


  @dev @workflowDigitale @testLite @mockNR @FlaagLiberiProfessionisti
  Scenario: [B2B_TIMELINE_7915_3] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA non Trovato - INIPEC non Trovato - INAD Trovato - Mock
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | 73194620511      |
      | digitalDomicile | NULL             |
      | recipientType   | PG               |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_digitalAddressSource | GENERAL  |
      | details_responseStatus       | OK       |
      | details_recIndex             | 0        |
      | details_sentAttemptMade      | 0        |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
#    controllato il mock e dovrebbe tornare inad 73194620511@pec.it
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INIPEC   | INAD         |


     #OK------->atocaloreirpino@pec.it
#  duplicato ri [B2B_TIMELINE_7597_2_5]
  #92051670641 Servizio Reale
#  @uat @workflowDigitale @realNR
#  Scenario: [B2B_TIMELINE_7597_2_1] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA risponde OK
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | recipientType   | PG               |
#      | taxId           | 92051670641      |
#      | digitalDomicile | NULL             |
#    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
#    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
#    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
#      | loadTimeline                 | true     |
#      | details                      | NOT_NULL |
#      | details_digitalAddressSource | GENERAL  |
#      | details_responseStatus       | OK       |
#      | details_recIndex             | 0        |
#      | details_sentAttemptMade      | 0        |
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
#    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
#      | iun | auto                               |
#      | log | retrieved digital address from IPA |

# DUPLICATO DI [B2B_TIMELINE_RECAPITI_PG_4
#     Controllare ---KO serve una PIVA che va sui servizi reali e dove Fallisce IPA e  INIPEC restituisce la PEC (ATTUALMENTE TUTTE LE PG RESTITUISCONO UN 200 OK PER IPA)..
#  @dev @workflowDigitale @ignore
#  Scenario: [B2B_TIMELINE_7597_2_4] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA risponde KO e viene fatta chiamata a INIPEC
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | recipientType   | PG               |
#      | taxId           | 23278600954      |
#      | digitalDomicile | NULL             |
#    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
#    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
#    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
#      | loadTimeline                 | true     |
#      | details                      | NOT_NULL |
#      | details_digitalAddressSource | GENERAL  |
#      | details_responseStatus       | OK       |
#      | details_recIndex             | 0        |
#      | details_sentAttemptMade      | 0        |
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
##    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
##      | iun  | auto         |
##      | log2 | pec found: 1 |
##      | log3 | valid pec: 1 |
##      | log  | IniPEC       |
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry |
#      | INIPEC   |

  #OK---------->aslnapoli1centro@pec.aslna1centro.it
  @uat @workflowDigitale @realNR
  Scenario: [B2B_TIMELINE_7597_2_5] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA risponde OK e non viene fatta chiamata a INIPEC
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | recipientType   | PG               |
      | taxId           | 06328131211      |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_digitalAddressSource | GENERAL  |
      | details_responseStatus       | OK       |
      | details_recIndex             | 0        |
      | details_sentAttemptMade      | 0        |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun | auto                               |
      | log | retrieved digital address from IPA |
    And verifico la assenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun | auto   |
      | log | IniPEC |

  #3 (MITTENTE) Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA risponde lista vuota e parte chiamata INIPEC
  #Accedere a PN mittente e inviare una notifica mono destinatario PF non inserendo alcun domicilio digitale (ne piattaforma ne speciale)
  #La notifica viene inviata ed è presente in elenco
  #La notifica prosegue per via digitale, in quanto viene trovato l’indirizzo da National Registry

  #OK------------>
  @workflowDigitale  @mockNR
  Scenario: [B2B_TIMELINE_7597_3] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA risponde lista vuota e parte chiamata INIPEC Trovato - Mock
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | recipientType   | PG               |
      | taxId           | 32546090609      |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_digitalAddressSource | GENERAL  |
      | details_responseStatus       | OK       |
      | details_recIndex             | 0        |
      | details_sentAttemptMade      | 0        |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun  | auto         |
      | log2 | pec found: 1 |
      | log  | IniPEC       |


  @workflowDigitale  @mockNR
  Scenario: [B2B_TIMELINE_7597_3_1] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA risponde lista vuota e parte chiamata INIPEC Real
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | recipientType   | PG               |
      | taxId           | 85001990176      |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_digitalAddressSource | GENERAL  |
      | details_responseStatus       | OK       |
      | details_recIndex             | 0        |
      | details_sentAttemptMade      | 0        |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INIPEC   |

  @hotfix26_2
  Scenario Outline: [B2B_HOTFIX_26.2_1] Verifica che in presenza dei taxId utilizzati, poiché Public Registry restituisce indirizzi incompleti, non viene effettuato il secondo tentativo
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination            | Test digitale ok          |
      | recipientType           | PG                        |
      | taxId                   | <taxId>                   |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-IRREPERIBILE_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_PROGRESS" al tentativo "ATTEMPT_0"
    And viene verificato che l'elemento di timeline "SEND_ANALOG_FEEDBACK" esista
      | loadTimeline            | true     |
      | details                 | NOT_NULL |
      | details_recIndex        | 0        |
      | details_sentAttemptMade | 0        |
      | details_responseStatus  | KO       |
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE" al tentativo "ATTEMPT_1"
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INIPEC   |
    Examples:
      | taxId       |
      #toponimo - Via - Civico null (NON DEVE FARE IL SECONDO TENTATIVO, ERROR: PNADDR003)
      | 30911420054 |
      #toponimo - Via - Civico stringhe vuote (NON DEVE FARE IL SECONDO TENTATIVO, ERROR: PNADDR003)
      | 97854290125 |
      #Civico assente (DEVE FARE IL SECONDO TENTATIVO)
      | 34565000469 |


    #Controllare ---KO serve una PIVA che va sui servizi reali e dove Fallisce IPA e  INIPEC mentre INAD restituisce la PEC (ATTUALMENTE TUTTE LE PG RESTITUISCONO UN 200 OK PER IPA)..
  @dev @workflowDigitale  @ignore
  Scenario: [B2B_TIMELINE_7597_5] Invio Notifica mono destinatario a PG con recupero del domicilio digitale - IPA e INIPEC risponde lista vuota e parte chiamata INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | recipientType   | PG               |
      | taxId           | 13022491008      |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_digitalAddressSource | GENERAL  |
      | details_responseStatus       | OK       |
      | details_recIndex             | 0        |
      | details_sentAttemptMade      | 0        |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    Then si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
      | registry | nextRegistry |
      | INIPEC   | INAD         |


  @workflowDigitale @fallbackINAD @mockNR
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PG_INIPEC_INAD_1] Invio verso PG con ricerca indirizzo IPA - INIPEC e INAD nessun indirizzo valido su INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale fallback INAD |
      | recipientType   | PG                          |
      | taxId           | 00534280912                 |
      | digitalDomicile | NULL                        |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_CALL"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE"
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INIPEC   | INAD         |
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun   | auto                          |
      | error | Invoking external service IPA |
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun   | auto         |
      | log   | IniPEC       |
      | error | valid pec: 0 |
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun   | auto                                     |
      | error | no valid pec found for recipientType: PG |
      | log   | INAD                                     |

# QUESTO è UN FLUSSO ANALOGICO
#  @workflowDigitale @fallbackINAD @mockNR
#  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PG_INIPEC_INAD_2] Invio verso PG con ricerca indirizzo IPA - INIPEC e INAD nessun indirizzo valido su INAD
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale fallback INAD |
#      | recipientType   | PG                          |
#      | taxId           | 71935270349                 |
#      | digitalDomicile | NULL                        |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_CALL"
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE"
#    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
#      | loadTimeline                 | true     |
#      | details                      | NOT_NULL |
#      | details_recIndex             | 0        |
#      | pollingTime                  | 40000    |
#      | details_digitalAddressSource | GENERAL  |
#      | details_sentAttemptMade      | 0        |
#      | details_isAvailable          | false    |
#    Then si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry | nextRegistry |
#      | INIPEC   | INAD         |


  @workflowDigitale @fallbackINAD @mockNR
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PG_INIPEC_INAD_3] Invio multidestinatario verso PG con ricerca indirizzo IPA - INIPEC e INAD cf non censito in INIPEC
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale fallback INAD |
      | recipientType   | PG                          |
      | taxId           | 71935270349                 |
      | digitalDomicile | NULL                        |
    And destinatario
      | taxId           | 00845483379 |
      | digitalDomicile | NULL        |
      | recipientType   | PG          |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_CALL"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE"
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    Then si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INIPEC   | INAD         |


  @workflowDigitale @fallbackINAD @mockNR
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PG_INIPEC_INAD_23] Invio verso PG con ricerca indirizzo IPA - INIPEC e INAD indirizzo trovato su INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale fallback INAD |
      | recipientType   | PG                          |
      | taxId           | 28223913097                 |
      | digitalDomicile | NULL                        |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_CALL"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE"
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
    Then si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INIPEC   | INAD         |
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun   | auto                                     |
      | error | no valid pec found for recipientType: PG |
      | log   | INAD                                     |