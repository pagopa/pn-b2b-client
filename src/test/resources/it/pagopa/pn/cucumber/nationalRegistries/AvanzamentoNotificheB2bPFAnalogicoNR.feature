Feature: avanzamento b2b notifica PF analogico con chiamata a National Registry (INAD-IPA-INIPEC)
  #DOMICILIO DIGITALE:
  #PF ---> INAD/INIPEC
  #PG ---> IPA/INIPEC/INAD

  #DOMICILIO FISICO:
  #PF ---> ANPR
  #PG ---> REGISTRO DELLE IMPRESE

  #1 (MITTENTE) Invio Notifica mono destinatario a PF con recupero del domicilio digitale - INAD OK
  #Accedere a PN mittente e inviare una notifica mono destinatario PF non inserendo alcun domicilio digitale (ne piattaforma ne speciale)
  #La notifica viene inviata ed è presente in elenco
  #La notifica prosegue per via digitale, in quanto viene trovato l’indirizzo da National Registry

  #Recupero del domicilio digitale di una Persona Fisica (INAD)
  #Inviare una notifica in ambiente UAT al destinatario (PF) con CF: MDEPLG67E41Z354G, inserendo come domicilio digitale la keyword “@fail.it"

  #Risultato:  La notifica viene inviata correttamente al domicilio digitale corrispondente al destinatario inserito (test@pec.it), recuperato tramite INAD.
 #OK---------->
  @FlagLiberiProfessionisti
  Scenario: [TC_RICERCA_DOMICILIO_DIGITALE_PF_INAD_INIPEC_4] Invio Notifica mono destinatario a PF senza recupero di domicili digitali nè in IniPec nè in INAD per cui il flusso prosegue per via analogica
  il destinatario non deve avere domicili digitali di piattaforma o speciali
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test inipec-inad - analogico |
      | taxId           | MRGVPC67R10H501Y             |
      | digitalDomicile | NULL                         |
    When la notifica viene inviata tramite api b2b dal "Comune_1" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    #    si controlla che non vi siano domicili digitali di piattaforma o speciali o generali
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
#    si controlla che il flusso abbia attraversato i registir INAD ed INIPEC
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |

  @workflowAnalogico @mockNR
  Scenario: [B2B_TIMELINE_7597_1_3] Invio Notifica mono destinatario a PF con recupero del domicilio digitale scaduto in INAD (Mock) -
  a causa del domicilio non valido in INAD , viene intrapreso il flusso digitale
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | TSTGNN80A01F839X |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun   | auto               |
      | log1  | valid pec: 0       |
      | log 3 | not expired pec: 0 |
      | log2  | pec found: 1       |
      | log   | INAD               |
#    controllo che il flusso preveda solamente INAD come registro anche nel caso di flag liberi professionisti perchè INAD non risponde 404 e il flusso procede verso ANPR come a flag spento
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagliberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_7597_1_3] Invio Notifica mono destinatario a PF con recupero del domicilio digitale scaduto in INAD (Mock) -
  a causa del domicilio non valido in INAD , viene intrapreso il flusso digitale
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | TSTGNN80A01F839X |
      | digitalDomicile | NULL             |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun   | auto               |
      | log1  | valid pec: 0       |
      | log 3 | not expired pec: 0 |
      | log2  | pec found: 1       |
      | log   | INAD               |
#    controllo che il flusso preveda  INAD ed inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |



# come [B2B_TIMELINE_ANALOG_76] ma con 890
  @dev @workflowAnalogico @testLite @mockNR
  Scenario: [B2B_TIMELINE_7915_5] Invio Notifica mono destinatario a PF con restituzione indirizzo fisico italiano da ANPR e spedizione 890- Mock
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario Gherkin Irreperibile e:
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun | auto                                                   |
      | log | retrieved physical address from ANPR for correlationId |


  @workflowAnalogico @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_76]  Invio Notifica mono destinatario a PF con restituzione indirizzo fisico italiano da ANPR e spedizione AR - Mock (successo al secondo tentativo)
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | FRMTTR76M06B715E         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And viene verificato che l'elemento di timeline "SEND_ANALOG_FEEDBACK" esista
      | loadTimeline            | true     |
      | details                 | NOT_NULL |
      | details_recIndex        | 0        |
      | details_sentAttemptMade | 0        |
      | details_responseStatus  | KO       |
      | details_physicalAddress | {}       |
    And viene verificato che l'elemento di timeline "SEND_ANALOG_FEEDBACK" esista
      | loadTimeline            | true                                                                             |
      | details                 | NOT_NULL                                                                         |
      | details_recIndex        | 0                                                                                |
      | details_sentAttemptMade | 1                                                                                |
      | details_responseStatus  | OK                                                                               |
      | details_physicalAddress | {"address": "Via Umbria 5/L KM 24123", "municipality": "PADOVA", "zip": "35127"} |
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And vengono letti gli eventi fino allo stato della notifica "DELIVERED" dalla PA "Comune_Multi"
#    controllo che sia stato trovato un indirizzo fisico in ANPR
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun | auto                                                   |
      | log | retrieved physical address from ANPR for correlationId |


  @workflowAnalogico @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_76_21]  Invio notifica mono destinatario a PF analogica con restituzione indirizzo fisico estero da ANPR - Mock
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | STRNVC80A01H501A         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And vengono letti gli eventi fino allo stato della notifica "DELIVERED" dalla PA "Comune_Multi"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun | auto                                                   |
      | log | retrieved physical address from ANPR for correlationId |
#    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti
  Scenario: [B2B_TIMELINE_ANALOG_76_21_2]  Invio notifica mono destinatario a PF analogica con restituzione indirizzo fisico estero da ANPR - Mock
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | STRNVC80A01H501A         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And vengono letti gli eventi fino allo stato della notifica "DELIVERED" dalla PA "Comune_Multi"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun | auto                                                   |
      | log | retrieved physical address from ANPR for correlationId |
#    si verifica che il flusso abbia attraversato i registir INAD ed INIPEC
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |


  @workflowAnalogico @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_76_3]  Invio notifica mono destinatario a PF analogica con restituzione indirizzo fisico italiano non trovato da ANPR - Mock
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | FNTLCU80T25F205R         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
    #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti
  Scenario: [B2B_TIMELINE_ANALOG_76_3_1]  Invio notifica mono destinatario a PF analogica con restituzione indirizzo fisico italiano non trovato da ANPR - Mock
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | FNTLCU80T25F205R         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
    #    si verifica che il flusso abbia attraversato solamente il registor INAD e Inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |


  @workflowAnalogico @mockNR
#    controllare presenza in pn-natioanlregistriesrequests IUN MRME-AUKM-RZRX-202612-G-1 (controolato ok)
  Scenario: [B2B-TEST_1] Invio notifica mono destinatario a PF in stato “irreperibile totale” INAD non Trovato - Mock
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di MILANO                |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | DVNLRD52D15M059P         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    And la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
    And verifico la presenza di un audit log su "/aws/ecs/pn-national-registries" negli ultimi 60 minuti riportante i seguenti dati nel messaggio
      | iun   | auto                           |
      | error | inad digital addresses is null |
     #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B-TEST_1_1] Invio notifica mono destinatario a PF in stato “irreperibile totale” INAD non Trovato - Mock
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di MILANO                |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | DVNLRD52D15M059P         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    And la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
     #    si verifica che il flusso abbia attraversato solamente il registor INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |


  @workflowAnalogico @mockNR @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_1] AR-Validazione sulla deduplica al secondo tentativo con VIA non valorizzato-nazionale
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | XVRPLN98S16L781X         |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
       #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_1_1] AR-Validazione sulla deduplica al secondo tentativo con VIA non valorizzato-nazionale
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | XVRPLN98S16L781X         |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
       #    si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |

  @workflowAnalogico @mockNR @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_C] 890 - Validazione sulla deduplica al secondo tentativo con VIA non valorizzato
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XVRPLN98S16L781X          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01
#     si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_C] 890 - Validazione sulla deduplica al secondo tentativo con VIA non valorizzato
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XVRPLN98S16L781X          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01
# si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |

  @workflowAnalogico @mockNR @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_2] AR-Validazione sulla deduplica al secondo tentativo con citta non valorizzato-nazionale
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | XVRCSR87M15L781X         |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
           #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_2_1] AR-Validazione sulla deduplica al secondo tentativo con citta non valorizzato-nazionale
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | XVRCSR87M15L781X         |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
        #    si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |

  @workflowAnalogico @mockNR @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_3] AR-Validazione sulla deduplica al secondo tentativo con citta e via non valorizzati-nazionale
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | XVRSFN76E31L781N         |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
#    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_3_1] AR-Validazione sulla deduplica al secondo tentativo con citta e via non valorizzati-nazionale
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | XVRSFN76E31L781N         |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
#      si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |

  @workflowAnalogico @mockNR @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_B] Multidestinatario Validazione sulla deduplica al secondo tentativo con campo mancante
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XVRPLN98S16L781X          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    And destinatario
      | denomination    | Test analogico ok |
      | taxId           | GNFRSS80A01G203W  |
      | digitalDomicile | NULL              |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW" per l'utente 1
#    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 1
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_B_2] Multidestinatario Validazione sulla deduplica al secondo tentativo con campo mancante
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XVRPLN98S16L781X          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    And destinatario
      | denomination    | Test analogico ok |
      | taxId           | GNFRSS80A01G203W  |
      | digitalDomicile | NULL              |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW" per l'utente 1
#    si verifica che il flusso abbia attraversato  INAD e inipec per il destinatario 0 (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |
#    per il destinatario 1 la pec è scaduta in inad quindi si va inipec
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 1
      | registry | nextRegistry |
      | INAD     | INIPEC       |


  @workflowAnalogico @mockNR @validazioneDeduplica
#    per questo CF il flusso diventerebbe digitale con flag attivo per uci non è stato aggiunto lo scenario corrispondente,
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_5] Validazione sulla deduplica al secondo tentativo con VIA non valorizzato-estero
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XXIFBN99A01D612K          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
    #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @workflowAnalogico @mockNR @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_6] Validazione sulla deduplica al secondo tentativo con citta non valorizzato-estero
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XVRLVC90A01H501P          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
    #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @mockNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_6] Validazione sulla deduplica al secondo tentativo con citta non valorizzato-estero
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | XVRLVC90A01H501P          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
    #    si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |

#    la via risulta valirizzata ad oggi sui mock
#  @workflowAnalogico @mockNR @validazioneDeduplica
#  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_7] Validazione sulla deduplica al secondo tentativo con citta e via non valorizzati-estero
#    Given viene generata una nuova notifica
#      | subject            | notifica analogica con cucumber |
#      | senderDenomination | Comune di palermo               |
#    And destinatario
#      | denomination            | Matteo Rossi              |
#      | taxId                   | XVRGPL80A01L781A          |
#      | recipientType           | PF                        |
#      | digitalDomicile         | NULL                      |
#      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
#    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
#    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"

  @work-item:QA-18853
  Scenario Outline: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_15] AR-Validazione sulla deduplica al secondo tentativo con <campi> senza lettere-estero
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Matteo Rossi             |
      | taxId                   | <taxId>                  |
      | recipientType           | PF                       |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
    Examples:
      | campi       | taxId                    |
      | VIA         | DA_DEFINIRE_PR4_VIA      |
      | citta       | DA_DEFINIRE_PR4_CITTA    |
      | citta e via | DA_DEFINIRE_PR4_ENTRAMBE |


  # seguono test sulla validazione normalizzatore batch -> NECESSARIO VAS ATTIVO

  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_8] Validazione sulla deduplica VAS indirizzo nazionale
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF Censito campi-mancanti |
      | taxId           | XVRPLN98S16L781X          |
      | digitalDomicile | NULL                      |
      | physicalAddress | NULL                      |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#        #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry |
#      | INAD     |
#
#  @FlagLiberiProfessionisti @mockNR
#  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_8_1] Validazione sulla deduplica VAS indirizzo nazionale
#    Given viene generata una nuova notifica
#      | subject               | invio notifica con cucumber |
#      | senderDenomination    | Comune di Palermo           |
#      | physicalCommunication | REGISTERED_LETTER_AR        |
#    And destinatario
#      | denomination    | PF Censito campi-mancanti |
#      | taxId           | XVRPLN98S16L781X          |
#      | digitalDomicile | NULL                      |
#      | physicalAddress | NULL                      |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
#    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
#      | loadTimeline           | true                                 |
#      | details                | NOT_NULL                             |
#      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
##si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry | nextRegistry |
#      | INAD     | INIPEC       |


  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_9] Validazione sulla deduplica VAS indirizzo nazionale
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF Censito campi-mancanti |
      | taxId           | XVRCSR87M15L781X          |
      | digitalDomicile | NULL                      |
      | physicalAddress | NULL                      |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#         #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry |
#      | INAD     |
#
#  @FlagLiberiProfessionisti @mockNR
#  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_9_1] Validazione sulla deduplica VAS indirizzo nazionale
#    Given viene generata una nuova notifica
#      | subject               | invio notifica con cucumber |
#      | senderDenomination    | Comune di Palermo           |
#      | physicalCommunication | REGISTERED_LETTER_AR        |
#    And destinatario
#      | denomination    | PF Censito campi-mancanti |
#      | taxId           | XVRCSR87M15L781X          |
#      | digitalDomicile | NULL                      |
#      | physicalAddress | NULL                      |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
#    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
#      | loadTimeline           | true                                 |
#      | details                | NOT_NULL                             |
#      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#  #si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry | nextRegistry |
#      | INAD     | INIPEC       |

  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_10] Validazione sulla deduplica VAS indirizzo nazionale
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF Censito campi-mancanti |
      | taxId           | XVRSFN76E31L781N          |
      | digitalDomicile | NULL                      |
      | physicalAddress | NULL                      |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#         #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry |
#      | INAD     |
#
#  @FlagLiberiProfessionisti @mockNR
#  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_10_1] Validazione sulla deduplica VAS indirizzo nazionale
#    Given viene generata una nuova notifica
#      | subject               | invio notifica con cucumber |
#      | senderDenomination    | Comune di Palermo           |
#      | physicalCommunication | REGISTERED_LETTER_AR        |
#    And destinatario
#      | denomination    | PF Censito campi-mancanti |
#      | taxId           | XVRSFN76E31L781N          |
#      | digitalDomicile | NULL                      |
#      | physicalAddress | NULL                      |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
#    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
#      | loadTimeline           | true                                 |
#      | details                | NOT_NULL                             |
#      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#    #si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry | nextRegistry |
#      | INAD     | INIPEC       |

  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_11] Validazione VAS indirizzo estero con citta non valorizzata
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF Censito campi-mancanti |
      | taxId           | XVRGPL80A01L781A          |
      | digitalDomicile | NULL                      |
      | physicalAddress | NULL                      |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#         #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry |
#      | INAD     |
#
#  @FlagLiberiProfessionisti @mockNR
#  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_11_1] Validazione VAS indirizzo estero con citta non valorizzata
#    Given viene generata una nuova notifica
#      | subject               | invio notifica con cucumber |
#      | senderDenomination    | Comune di Palermo           |
#      | physicalCommunication | REGISTERED_LETTER_AR        |
#    And destinatario
#      | denomination    | PF Censito campi-mancanti |
#      | taxId           | XVRGPL80A01L781A          |
#      | digitalDomicile | NULL                      |
#      | physicalAddress | NULL                      |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
#    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
#      | loadTimeline           | true                                 |
#      | details                | NOT_NULL                             |
#      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
##si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry | nextRegistry |
#      | INAD     | INIPEC       |

  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_12] Validazione VAS indirizzo estero con via non valorizzata
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF Censito campi-mancanti |
      | taxId           | XVRLVC90A01H501P          |
      | digitalDomicile | NULL                      |
      | physicalAddress | NULL                      |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#         #    si verifica che il flusso abbia attraversato solamente il registor INAD (flag liberi professionisti spento)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry |
#      | INAD     |
#
#  @FlagLiberiProfessionisti @mockNR
#  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_12_1] Validazione VAS indirizzo estero con via non valorizzata
#    Given viene generata una nuova notifica
#      | subject               | invio notifica con cucumber |
#      | senderDenomination    | Comune di Palermo           |
#      | physicalCommunication | REGISTERED_LETTER_AR        |
#    And destinatario
#      | denomination    | PF Censito campi-mancanti |
#      | taxId           | XVRLVC90A01H501P          |
#      | digitalDomicile | NULL                      |
#      | physicalAddress | NULL                      |
#    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
#    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
#      | loadTimeline           | true                                 |
#      | details                | NOT_NULL                             |
#      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
#  #si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
#    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
#      | registry | nextRegistry |
#      | INAD     | INIPEC       |

  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_13] Validazione VAS indirizzo estero con via e citta non valorizzate
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF Censito campi-mancanti |
      | taxId           | XXIFBN99A01D612K          |
      | digitalDomicile | NULL                      |
      | physicalAddress | NULL                      |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |

  # QA-17189 / PN-20973: verifica del rifiuto B2B; i risultati per indirizzo di Address Manager richiedono una verifica distinta.
  @validazioneDeduplica
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_14] Validazione VAS multidestinatario con un indirizzo estero incompleto
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF estero campi mancanti |
      | taxId           | XVRLVC90A01H501P         |
      | digitalDomicile | NULL                     |
      | physicalAddress | NULL                     |
    And destinatario
      | denomination    | PF indirizzo valido |
      | taxId           | FRMTTR76M06B715E    |
      | digitalDomicile | NULL                |
      | physicalAddress | NULL                |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |


#  seguono test sulla deduplica su ANPR reale - solo ambiente UAT

  @validazioneDeduplicaUAT @realNR
#    LO STESSO cf ANDREBBE IN DIGITALE CON FLAG LIBERIPROFESSIONISTI
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_IT_NAD_UAT] Validazione sulla deduplica al secondo tentativo con citta non valorizzato-estero-ANPR reale
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
    And destinatario
      | denomination            | Matteo Rossi              |
      | taxId                   | KRSJSM88S03H501A          |
      | recipientType           | PF                        |
      | digitalDomicile         | NULL                      |
      | physicalAddress_address | Via@FAIL-Irreperibile_890 |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_FEEDBACK" al tentativo "ATTEMPT_0"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "PREPARE_ANALOG_DOMICILE_FAILURE" con failureCause "D01"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE_CREATION_REQUEST"
#    si verifica che il flusso abbia attraversato il registro INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @validazioneDeduplicaUAT @realNR
  Scenario: [B2B_TIMELINE_ANALOG_VALIDAZIONE_DEDUPLICA_14] Validazione VAS multidestinatario con un indirizzo estero incompleto manda notifica in REFUSED
  se almeno un indirizzo non è valido
    Given viene generata una nuova notifica
      | subject               | invio notifica con cucumber |
      | senderDenomination    | Comune di Palermo           |
      | physicalCommunication | REGISTERED_LETTER_AR        |
    And destinatario
      | denomination    | PF estero campi mancanti |
      | taxId           | KRSJSM88S03H501A         |
      | digitalDomicile | NULL                     |
      | physicalAddress | NULL                     |
    And destinatario
      | denomination    | PF indirizzo valido |
      | taxId           | FRMTTR76M06B715E    |
      | digitalDomicile | NULL                |
      | physicalAddress | NULL                |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
    #    si verifica che il flusso abbia attraversato il registro INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 1
      | registry |
      | INAD     |


  @workflowAnalogico @realNR @uatEnvCondition
  Scenario: [B2B_TIMELINE_ANALOG_76_1]  PA mittente: invio notifica analogica con restituzione indirizzo fisico italiano da ANPR Real
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | STTSGT90A01H501J         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And vengono letti gli eventi fino allo stato della notifica "DELIVERED" dalla PA "Comune_Multi"
    #    si verifica che il flusso abbia attraversato il registro INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @FlagLiberiProfessionisti @realNR @uatEnvCondition
  Scenario: [B2B_TIMELINE_ANALOG_76_1]  PA mittente: invio notifica analogica con restituzione indirizzo fisico italiano da ANPR Real
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | STTSGT90A01H501J         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And vengono letti gli eventi fino allo stato della notifica "DELIVERED" dalla PA "Comune_Multi"
    #    si verifica che il flusso abbia attraversato il registro INAD e inipec (flag liberi professionisti acceso)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry | nextRegistry |
      | INAD     | INIPEC       |


  @workflowAnalogico @realNR @uatEnvCondition
    #    LO STESSO cf ANDREBBE IN DIGITALE CON FLAG LIBERIPROFESSIONISTI
  Scenario: [B2B_TIMELINE_ANALOG_76_2]  PA mittente: invio notifica analogica con restituzione indirizzo fisico estero da ANPR Real
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | TTVSGT90A01H501H         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "ANALOG_SUCCESS_WORKFLOW"
    And vengono letti gli eventi fino allo stato della notifica "DELIVERED" dalla PA "Comune_Multi"
      #    si verifica che il flusso abbia attraversato il registro INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

  @workflowAnalogico @realNR
  Scenario: [B2B_TIMELINE_ANALOG_76_4]  PA mittente: invio notifica analogica con restituzione indirizzo fisico italiano non trovato da ANPR Real
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
    And destinatario
      | denomination            | Test AR Fail 2           |
      | taxId                   | NNTNRZ80A01H501D         |
      | digitalDomicile         | NULL                     |
      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    Then vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"
    #    si verifica che il flusso abbia attraversato il registro INAD (flag liberi professionisti spento)
    And si verifica tramite tabella pn-NationalRegistriesRequests che i registri interrogati siano i seguenti per il destinatario 0
      | registry |
      | INAD     |

#    DULICATO DI [B2B_TIMELINE_ANALOG_76_4]
#  @workflowAnalogico @realNR
#  Scenario: [B2B-TEST_1_2] Invio Notifica mono destinatario a PF con recupero del domicilio digitale INAD Real KO
#    Given viene generata una nuova notifica
#      | subject               | notifica analogica con cucumber |
#      | senderDenomination    | Comune di MILANO                |
#      | physicalCommunication | AR_REGISTERED_LETTER            |
#    And destinatario
#      | denomination            | Test AR Fail 2           |
#      | taxId                   | NNTNRZ80A01H501D         |
#      | digitalDomicile         | NULL                     |
#      | physicalAddress_address | Via@FAIL-Irreperibile_AR |
#    And la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
#    And vengono letti gli eventi fino all'elemento di timeline della notifica "COMPLETELY_UNREACHABLE"


#  1. CF: XVRPLN98S16L781X  -> campo Via/Indirizzo non valorizzato;
#  2. CF: XVRCSR87M15L781X  -> campo Città/Località non valorizzato;
#  3. CF: XVRSFN76E31L781N  -> campi Via/Indirizzo e Città/Località non valorizzati.

#indirizzi esteri:
#  1. XXIFBN99A01D612K no address e municipality
#  2. XVRLVC90A01H501P no address
#  3. XVRGPL80A01L781A no municipality

#  ANPR REALE Italiano / no address KRSJSM88S03H501A

  @uat @workflowAnalogico @realNR
  Scenario: [B2B_TIMELINE_7597_1] Invio Notifica mono destinatario a PF con recupero del domicilio digitale - INAD reale non valido. Flusso prosegue analogicamente
  inipec non viene chiamato in quanto INAD risponde 200 con mail non valida e non 404.
    Given viene generata una nuova notifica
      | subject            | invio notifica con cucumber |
      | senderDenomination | Comune di milano            |
    And destinatario
      | denomination    | Test digitale ok |
      | taxId           | TRVVCN73H02L259I |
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
      | iun  | auto                              |
      | log1 | inad digital address is not valid |


