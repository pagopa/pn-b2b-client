Feature: calcolo costo notifica in base ai grammi con notifiche RS

  Background:
    Given viene rimossa se presente la pec di piattaforma di "Mario Gherkin"

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_RS-20GR_1] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject            | <SUBJECT>         |
      | senderDenomination | Comune di palermo |
      | feePolicy          | DELIVERY_MODE     |
      | document           | DOC_4_PG;         |
    And destinatario Mario Gherkin e:
      | digitalDomicile_address      | test@fail.it   |
      | physicalAddress_address      | Via@ok_RS      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_SIMPLE_REGISTERED_LETTER"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 60010 | 453   | BARBARA                 | AN       | notifica analogica FSU         |
      | 04100 | 374   | LE FERRIERE             | LT       | notifica analogica RECAPITISTA |
      | 00123 | 343   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 00018 | 443   | CRETONE                 | RM       | notifica analogica RECAPITISTA |
      | 70124 | 282   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 60012 | 453   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60126 | 382   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 80022 | 410   | ARZANO                  | NA       | notifica analogica RECAPITISTA |
      | 84124 | 347   | SALERNO                 | SA       | notifica analogica RECAPITISTA |
      | 80129 | 320   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 27062 | 443   | CAMPOSPINOSO ALBAREDO   | PV       | notifica analogica RECAPITISTA |
      | 92038 | 426   | MONTEVAGO               | AG       | notifica analogica RECAPITISTA |
      | 92044 | 426   | PALMA DI MONTECHIARO    | AG       | notifica analogica RECAPITISTA |

      | 14027 | 450   | TONENGO                 | AT       | notifica analogica RECAPITISTA |
      | 90010 | 426   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 453   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |

      | 84022 | 410   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 426   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 426   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 443   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 443   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 443   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 443   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 443   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 443   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 443   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 443   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 443   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 443   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 443   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 443   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 443   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 443   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 443   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 85020 | 453   | ATELLA                  | PZ       | notifica analogica RECAPITISTA |
      | 83041 | 410   | AQUILONIA               | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_RS-20GR_2] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
      | feePolicy          | DELIVERY_MODE                   |
      | document           | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile_address | test@fail.it |
      | physicalAddress_State   | <state>      |
      | physicalAddress_zip     | ZONE_1       |
      | physicalAddress_address | Via@ok_RIS   |
      | payment_pagoPaForm      | NOALLEGATO   |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_SIMPLE_REGISTERED_LETTER"
    And viene verificato il costo = "740" della notifica
    Examples:
      | state              |
      | ALBANIA            |
      | MACEDONIA DEL NORD |
      | KOSOVO             |
      | BOSNIA-ERZEGOVINA  |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_RS-20GR_3] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
      | feePolicy          | DELIVERY_MODE                   |
      | document           | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile_address | test@fail.it |
      | physicalAddress_State   | <state>      |
      | physicalAddress_zip     | ZONE_2       |
      | physicalAddress_address | Via@ok_RIS   |
      | payment_pagoPaForm      | NOALLEGATO   |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_SIMPLE_REGISTERED_LETTER"
    And viene verificato il costo = "855" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_RS-20GR_4] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
      | feePolicy          | DELIVERY_MODE                   |
      | document           | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile_address | test@fail.it |
      | physicalAddress_State   | <state>      |
      | physicalAddress_zip     | ZONE_3       |
      | physicalAddress_address | Via@ok_RIS   |
      | payment_pagoPaForm      | NOALLEGATO   |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_SIMPLE_REGISTERED_LETTER"
    And viene verificato il costo = "907" della notifica
    Examples:
      | state       |
      | AUSTRALIA   |
      | MIDWAY      |
      | PHOENIX     |
      | SANTA CROCE |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_RS-CAP_DISMESSO_1] (Gennaio) Invio notifica verso CAP dismesso su raccomandata semplice RS e verifica rifiuto della notifica
    Given viene generata una nuova notifica
      | subject            | notifica analogica con cucumber |
      | senderDenomination | Comune di palermo               |
      | feePolicy          | DELIVERY_MODE                   |
      | document           | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile_address      | test@fail.it   |
      | physicalAddress_address      | Via@ok_RS      |
      | physicalAddress_zip          | <CAP>          |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "REFUSED"
    Then viene verificato che l'elemento di timeline "REQUEST_REFUSED" esista
      | loadTimeline           | true                                 |
      | details                | NOT_NULL                             |
      | details_refusalReasons | [{"errorCode": "NOT_VALID_ADDRESS"}] |
    Examples:
      | CAP   | MUNICIPALITY | PROVINCE |
      | 09064 | SEUI         | OG       |
