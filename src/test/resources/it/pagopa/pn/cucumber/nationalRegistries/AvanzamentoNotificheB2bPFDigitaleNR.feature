Feature: avanzamento b2b notifica PF  difgitale con chiamata a National Registry (INAD-IPA-INIPEC)




#      #OK------------>test@pec.it CASO PRESENTE IN  [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_*]
#  @uat @workflowDigitale @realNR
#  Scenario: [B2B_TIMELINE_7597_4_1] Invio Notifica mono destinatario a PF con recupero del domicilio digitale IN INAD
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | taxId           | FRNGRG88A64A794S |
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
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry |
#      | INAD     |

#  DUPLICATO DI [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_3]
#  @workflowDigitale @mockNR
#  Scenario: [B2B_TIMELINE_7597_1_1] Invio Notifica mono destinatario a PF con recupero del domicilio digitale – INAD Trovato - Mock
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | taxId           | JHKRFU96H15F068N |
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
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry |
#      | INAD     |

#          DUPLICATO DI [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_INIPEC_4]
#  @workflowDigitale @mockNR
#  Scenario: [B2B_TIMELINE_7597_1_2] Invio Notifica mono destinatario a PF con recupero del domicilio digitale - INAD Mock KO
#    Given viene generata una nuova notifica
#      | subject               | invio notifica con cucumber |
#      | senderDenomination    | Comune di milano            |
#      | physicalCommunication | AR_REGISTERED_LETTER        |
#    And destinatario
#      | denomination            | Test digitale ok         |
#      | taxId                   | JPCRPP78D43F165N         |
#      | digitalDomicile         | NULL                     |
#      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
#    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE"
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry | nextRegistry |
#      | INAD     | INIPEC       |

  #2 (MITTENTE) Invio Notifica mono destinatario a PF con recupero del domicilio digitale - IPA risponde OK
  #Accedere a PN mittente e inviare una notifica mono destinatario PF non inserendo alcun domicilio digitale (ne piattaforma ne speciale)
  #La notifica viene inviata ed è presente in elenco
  #La notifica prosegue per via digitale, in quanto viene trovato l’indirizzo da National Registry
  #IPA puo essere chiamata per recuperare il domicilio digitale di una PF ????
  #VMEZ-JEPN-JGDH-202309-Q-1 ----Controllare KO verificare se esiste un CF per PF per accedere IPA servizio reale....
  #Mock PPPPLT80A01H501V

  #OK------------>
#  @workflowDigitale @mockNR #da non considerare una volta che liberiProfessionisti ha il flag a true
#  Scenario: [B2B_TIMELINE_7597_2] Invio Notifica mono destinatario a PF con recupero del domicilio digitale - IPA risponde OK
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | taxId           | DRCMRA80A01H501L |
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
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry |
#      | INAD     |

  @liberiProfessionisti # scenario 10
  Scenario: [B2B_TIMELINE_RECAPITI_PF_3] Invio Notifica multi destinatario a PF con recupero del domicilio digitale in INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination            | Test digitale ok          |
      | taxId                   | DRCMRA80A01H501L          |
      | digitalDomicile_address | testpagopa3@pec.pagopa.it |
    And destinatario
      | denomination            | Test digitale ok          |
      | taxId                   | PPPPLT80A01H501V          |
      | digitalDomicile_address | testpagopa3@pec.pagopa.it |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true                                         |
      | details                      | NOT_NULL                                     |
      | details_responseStatus       | OK                                           |
      | details_sendingReceipts      | [{"id": null, "system": null}]               |
      | details_digitalAddress       | {"address": "esempio@pec.it", "type": "PEC"} |
      | details_recIndex             | 0                                            |
      | details_digitalAddressSource | GENERAL                                      |
      | details_sentAttemptMade      | 0                                            |
    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
      | loadTimeline                 | true                                                  |
      | details                      | NOT_NULL                                              |
      | details_responseStatus       | OK                                                    |
      | details_sendingReceipts      | [{"id": null, "system": null}]                        |
      | details_digitalAddress       | {"address": "PPPPLT80A01H501V@pec.it", "type": "PEC"} |
      | details_recIndex             | 1                                                     |
      | details_digitalAddressSource | GENERAL                                               |
      | details_sentAttemptMade      | 0                                                     |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
      | registry |
      | INAD     |

  #OK------------>
                             #  DUPLICATO DI [B2B_TIMELINE_RECAPITI_PF_4]
#  @workflowDigitale @mockNR
#  Scenario: [B2B_TIMELINE_7597_2_2] Invio Notifica mono destinatario a PF con recupero del domicilio digitale in INAD
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | recipientType   | PF               |
#      | taxId           | PRVMNL80A01F205M |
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
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry |
#      | INAD     |

  #OK------------>
#  @workflowDigitale @mockNR # da eliminare per lo scenario 1 quando il feature flag di liberi professionisti è a true
#  Scenario: [B2B_TIMELINE_7597_2_3] Invio Notifica mono destinatario a PF con recupero del domicilio digitale - IPA risponde KO e viene fatta chiamata a INIPEC
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | recipientType   | PF               |
#      | taxId           | DRCMRA80A01H501L |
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

#                  INSERITO IN [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_3]
#  @mockNR @liberiProfessionisti # scenario 1
#  Scenario: [B2B_TIMELINE_RECAPITI_PF_4] Invio Notifica mono destinatario a PF con recupero del domicilio digitale in INAD
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | recipientType   | PF               |
#      | taxId           | DRCMRA80A01H501L |
#      | digitalDomicile | NULL             |
#    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
#    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
#    And viene verificato che l'elemento di timeline "SEND_DIGITAL_FEEDBACK" esista
#      | loadTimeline                 | true                                         |
#      | details                      | NOT_NULL                                     |
#      | details_responseStatus       | OK                                           |
#      | details_sendingReceipts      | [{"id": null, "system": null}]               |
#      | details_digitalAddress       | {"address": "esempio@pec.it", "type": "PEC"} |
#      | details_recIndex             | 0                                            |
#      | details_digitalAddressSource | GENERAL                                      |
#      | details_sentAttemptMade      | 0                                            |
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry |
#      | INAD     |

 #4 (MITTENTE) Invio Notifica mono destinatario a PF con recupero del domicilio digitale - IPA e INIPEC risponde lista vuota e parte chiamata INAD
  #Accedere a PN mittente e inviare una notifica mono destinatario PF non inserendo alcun domicilio digitale (ne piattaforma ne speciale)
  #La notifica viene inviata ed è presente in elenco
  #La notifica prosegue per via digitale, in quanto viene trovato l’indirizzo da National Registry

                                   #  DUPLICATO DI [B2B_TIMELINE_RECAPITI_PF_4]
 #Esempio: CF RMSLSO31M04Z404R (mock server)
 # La notifica prosegue per via digitale, in quanto viene trovato l’indirizzo da National Registry
  #OK------------>
#  @workflowDigitale @mockNR
#  Scenario: [B2B_TIMELINE_7597_4] Invio Notifica mono destinatario a PF con recupero del domicilio digitale - IPA e INIPEC risponde lista vuota e parte chiamata INAD
#    Given viene generata una nuova notifica
#      | subject            | invio notifica con cucumber |
#      | senderDenomination | Comune di milano            |
#    And destinatario
#      | denomination    | Test digitale ok |
#      | taxId           | RMSLSO31M04Z404R |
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
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
#      | registry | nextRegistry |
#      | INIPEC   | INAD         |



  @PFinipec
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_1] Invio Notifica mono destinatario a PF con recupero del solo domicilio digitale personale su INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok INAD |
      | taxId           | PPPPLT80A01H501V      |
      | digitalDomicile | NULL                  |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che nell'elemento di timeline della notifica "PUBLIC_REGISTRY_RESPONSE" sia presente il campo Digital Address da National Registry
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | PLATFORM |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | pollingTime                  | 40000    |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And vengono letti gli eventi fino all'elemento di timeline della notifica "DIGITAL_SUCCESS_WORKFLOW"
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                         |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]           |
      | details                | NOT_NULL                                     |
      | pollingTime            | 40000                                        |
      | details_digitalAddress | {"address": "example@pec.it", "type": "PEC"} |
      | details_recIndex       | 0                                            |
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | pollingTime                  | 40000    |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
        #    verifico la presenza di 1 mail valida. La ricerca nella pn-NationalRegistriesRequests non comporta record quando il registro chiamato è unico
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun  | auto         |
      | log1 | valid pec: 1 |
      | log2 | pec found: 1 |
      | log  | INAD         |

  @PFinipec
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_2] Invio Notifica mono destinatario a PF con recupero del solo domicilio digitale professionale su INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | WDSTKB60E09L538U |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | PLATFORM |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                                    |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]                      |
      | details                | NOT_NULL                                                |
      | details_digitalAddress | {"address": "WDSTKB60E09L538U@nopec.it", "type": "PEC"} |
      | details_recIndex       | 0                                                       |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
    #    verifico la presenza di 1 mail valida. La ricerca nella pn-NationalRegistriesRequests non comporta record quando il registro chiamato è unico
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun  | auto         |
      | log1 | valid pec: 1 |
      | log2 | pec found: 1 |
      | log  | INAD         |

  @PFinipec @mockNR @liberiProfessionisti @workflowDigitale
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_3] Invio Notifica mono destinatario a PF con recupero di domicili digitali su INAD
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | DRCMRA80A01H501L |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | PLATFORM |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | pollingTime                  | 40000    |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun  | auto         |
      | log1 | pec found: 2 |
      | log2 | INAD         |
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                                   |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]                     |
      | pollingTime            | 40000                                                  |
      | details                | NOT_NULL                                               |
      | details_digitalAddress | {"address": "example@OK-pecSuccess.it", "type": "PEC"} |
      | details_recIndex       | 0                                                      |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | GENERAL  |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |

  @PFinipec
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_4] Invio Notifica mono destinatario a PF con recupero di domicili digitali su INAD e mail personale non valida per cui l'invio avviene verso il domicilio digitale professionale
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | CRCPPP80A01H501W |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | PLATFORM |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | pollingTime                  | 40000    |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | GENERAL  |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                                |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]                  |
      | pollingTime            | 40000                                               |
      | details                | NOT_NULL                                            |
      | details_digitalAddress | {"address": "professionista@pec.it", "type": "PEC"} |
      | details_recIndex       | 0                                                   |
#    verifico la presenza di 2 mail di cui una valida. La ricerca nella pn-NationalRegistriesRequests non comporta record quando il registro chiamato è unico
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun  | auto         |
      | log1 | valid pec: 1 |
      | log2 | pec found: 2 |
      | log  | INAD         |


  @PFinipec
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_INIPEC_1] Invio Notifica mono destinatario a PF con recupero del domicilio digitale impresa in IniPec – INAD non trovato
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok INIPEC |
      | taxId           | DRCDVD87M07E243W        |
      | digitalDomicile | NULL                    |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | PLATFORM |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                                  |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]                    |
      | pollingTime            | 40000                                                 |
      | details                | NOT_NULL                                              |
      | details_digitalAddress | {"address": "DRCDVD87M07E243W@pec.it", "type": "PEC"} |
      | details_recIndex       | 0                                                     |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
      | registry | nextRegistry |
      | INAD     | INIPEC       |


  @PFinipec
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_INIPEC_2] Invio Notifica mono destinatario a PF con recupero di più domicili digitali profesionali in IniPec – INAD non trovato
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok INIPEC |
      | taxId           | DLGMRA73D41F839C        |
      | digitalDomicile | NULL                    |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | pollingTime                  | 40000    |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | PLATFORM |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | pollingTime                  | 40000    |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                                 |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]                   |
      | pollingTime            | 40000                                                |
      | details                | NOT_NULL                                             |
      | details_digitalAddress | {"address": "professionista1@pec.it", "type": "PEC"} |
      | details_recIndex       | 0                                                    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | GENERAL  |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti
      | registry | nextRegistry |
      | INAD     | INIPEC       |
#    verifico più pec in inipec
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 40 minuti riportante i seguenti dati nel messaggio
      | iun  | auto         |
      | log2 | IniPEC       |
      | log1 | valid pec: 3 |


  @PFinipec
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_INIPEC_3] Invio Notifica mono destinatario a PF con recupero dei domicili digitali in IniPec – INAD lista vuota
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok INIPEC |
      | taxId           | PRPMGG80A41H501W        |
      | digitalDomicile | NULL                    |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | PLATFORM |
      | details_sentAttemptMade      | 0        |
      | pollingTime                  | 40000    |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | details_sentAttemptMade      | 0        |
      | pollingTime                  | 40000    |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "DIGITAL_SUCCESS_WORKFLOW" esista
      | loadTimeline           | true                                         |
      | legalFactsIds          | [{"category": "DIGITAL_DELIVERY"}]           |
      | details                | NOT_NULL                                     |
      | pollingTime            | 40000                                        |
      | details_digitalAddress | {"address": "esempio@pec.it", "type": "PEC"} |
      | details_recIndex       | 0                                            |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | GENERAL  |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | true     |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |
#    verifico INAD lista vuota
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun   | auto                           |
      | error | inad digital addresses is null |


  @PFinipec @workflowDigitale @mockNR
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_INIPEC_4] Invio Notifica mono destinatario a PF senza recupero di domicili digitali nè in IniPec nè in INAD per cui il flusso prosegue per via analogica
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test inipec-inad - analogico |
      | taxId           | MRGVPC67R10H501Y             |
      | digitalDomicile | NULL                         |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | pollingTime                  | 40000    |
      | details_digitalAddressSource | PLATFORM |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | SPECIAL  |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "GET_ADDRESS" esista
      | loadTimeline                 | true     |
      | details                      | NOT_NULL |
      | details_recIndex             | 0        |
      | details_digitalAddressSource | GENERAL  |
      | pollingTime                  | 40000    |
      | details_sentAttemptMade      | 0        |
      | details_isAvailable          | false    |
    And viene verificato che l'elemento di timeline "ANALOG_SUCCESS_WORKFLOW" esista
      | details     | NOT_NULL |
      | pollingTime | 60000    |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |


