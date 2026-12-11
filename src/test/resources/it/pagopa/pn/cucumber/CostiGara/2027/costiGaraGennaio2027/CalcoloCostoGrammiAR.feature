Feature: calcolo costo notifica in base ai grammi con notifiche AR

  Background:
    Given viene rimossa se presente la pec di piattaforma di "Mario Gherkin"

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-20GR_1] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>            |
      | senderDenomination    | Comune di palermo    |
      | physicalCommunication | AR_REGISTERED_LETTER |
      | feePolicy             | DELIVERY_MODE        |
      | document              | DOC_4_PG;            |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 534   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 592   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 534   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 444   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 90088 | 556   | SAN CIPIRELLO           | PA       | notifica analogica RECAPITISTA |
      | 88071 | 592   | STALETTI                | CZ       | notifica analogica RECAPITISTA |
      | 85036 | 585   | ROCCANOVA               | PZ       | notifica analogica RECAPITISTA |
      | 21009 | 578   | BARDELLO                | VA       | notifica analogica RECAPITISTA |
      | 64011 | 571   | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 86170 | 513   | ISERNIA                 | IS       | notifica analogica RECAPITISTA |
      | 95056 | 556   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 541   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 592   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 541   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 541   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 556   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 578   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 578   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 578   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 578   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 578   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 578   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 578   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 578   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 578   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 578   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 578   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 578   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 578   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 578   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 578   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 592   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 541   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-21GR_2] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 21gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>            |
      | senderDenomination    | Comune di palermo    |
      | physicalCommunication | AR_REGISTERED_LETTER |
      | feePolicy             | DELIVERY_MODE        |
      | document              | DOC_5_PG;            |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 592   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 658   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 592   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 484   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |

      | 74021 | 458   | CAROSINO                | TA       | notifica analogica RECAPITISTA |
      | 95056 | 617   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 613   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 658   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 613   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 613   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 617   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 642   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 642   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 642   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 642   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 642   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 642   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 642   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 642   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 642   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 642   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 642   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 642   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 642   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 642   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 642   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 658   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 613   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-50GR_3] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 50gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>            |
      | senderDenomination    | Comune di palermo    |
      | physicalCommunication | AR_REGISTERED_LETTER |
      | feePolicy             | DELIVERY_MODE        |
      | document              | DOC_8_PG;DOC_8_PG;   |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 609   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 675   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 609   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 501   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 91030 | 630   | SAN VITO LO CAPO        | TP       | notifica analogica RECAPITISTA |
      | 36049 | 675   | SOVIZZO                 | VI       | notifica analogica RECAPITISTA |
      | 63094 | 675   | BISIGNANO               | AP       | notifica analogica RECAPITISTA |
      | 64011 | 571   | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 86170 | 513   | ISERNIA                 | IS       | notifica analogica RECAPITISTA |
      | 95056 | 634   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 630   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 675   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 630   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 630   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 634   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 659   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 659   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 659   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 659   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 659   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 659   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 659   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 659   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 659   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 659   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 659   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 659   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 659   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 659   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 659   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 675   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 630   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-51GR_4] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 51gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                   |
      | senderDenomination    | Comune di palermo           |
      | physicalCommunication | AR_REGISTERED_LETTER        |
      | feePolicy             | DELIVERY_MODE               |
      | document              | DOC_8_PG;DOC_8_PG;DOC_1_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 648   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 720   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 648   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 541   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |

      | 28028 | 713   | PETTENASCO              | NO       | notifica analogica RECAPITISTA |
      | 95056 | 675   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 670   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 720   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 670   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 670   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 675   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 703   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 703   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 703   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 703   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 703   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 703   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 703   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 703   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 703   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 703   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 703   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 703   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 703   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 703   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 703   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 720   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 670   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-100GR_5] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 100gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                     |
      | senderDenomination    | Comune di palermo                             |
      | physicalCommunication | AR_REGISTERED_LETTER                          |
      | feePolicy             | DELIVERY_MODE                                 |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 679   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 750   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 679   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 571   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 91032 | 706   | PETROSINO               | TP       | notifica analogica RECAPITISTA |

      | 80146 | 437   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 95056 | 706   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 701   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 750   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 701   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 701   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 706   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 733   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 733   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 733   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 733   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 733   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 733   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 733   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 733   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 733   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 733   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 733   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 733   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 733   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 733   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 733   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 750   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 701   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-101GR_6] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 101gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                    |
      | senderDenomination    | Comune di palermo                            |
      | physicalCommunication | AR_REGISTERED_LETTER                         |
      | feePolicy             | DELIVERY_MODE                                |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 722   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 800   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 722   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 615   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 90020 | 751   | CASTELLANA SICULA       | PA       | notifica analogica RECAPITISTA |
      | 64100 | 502   | TERAMO                  | TE       | notifica analogica RECAPITISTA |
      | 86081 | 800   | AGNONE                  | IS       | notifica analogica RECAPITISTA |
      | 95056 | 751   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 744   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 800   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 744   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 744   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 751   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 782   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 782   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 782   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 782   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 782   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 782   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 782   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 782   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 782   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 782   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 782   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 782   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 782   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 782   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 782   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 800   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 744   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-250GR_7] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 250gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                       |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 821   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 898   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 821   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 713   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 92035 | 850   | JOPPOLO GIANCAXIO       | AG       | notifica analogica RECAPITISTA |

      | 87030 | 898   | SAN VINCENZO LA COSTA   | CS       | notifica analogica RECAPITISTA |
      | 95056 | 850   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 843   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 898   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 843   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 843   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 850   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 881   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 881   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 881   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 881   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 881   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 881   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 881   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 881   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 881   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 881   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 881   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 881   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 881   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 881   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 881   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 898   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 843   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-251GR_8] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 251gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                       |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 856   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 938   | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 856   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 748   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 51018 | 571   | PIEVE A NIEVOLE         | PT       | notifica analogica RECAPITISTA |
      | 64100 | 502   | TERAMO                  | TE       | notifica analogica RECAPITISTA |
      | 86081 | 938   | AGNONE                  | IS       | notifica analogica RECAPITISTA |
      | 95056 | 887   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 879   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 938   | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 879   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 879   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 887   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 919   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 919   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 919   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 919   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 919   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 919   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 919   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 919   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 919   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 919   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 919   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 919   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 919   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 919   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 919   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 938   | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 879   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-350GR_9] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 350gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                        |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 920   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 1002  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 920   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 813   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |

      | 95058 | 952   | CAMPOROTONDO ETNEO      | CT       | notifica analogica RECAPITISTA |
      | 44026 | 585   | MESOLA                  | FE       | notifica analogica RECAPITISTA |
      | 95056 | 952   | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 943   | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 1002  | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 943   | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 943   | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 952   | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 983   | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 983   | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 983   | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 983   | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 983   | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 983   | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 983   | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 983   | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 983   | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 983   | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 983   | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 983   | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 983   | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 983   | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 983   | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 1002  | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 943   | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-351GR_10] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 351gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                        |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 995   | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 1089  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 995   | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 888   | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 95056 | 1031  | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 1018  | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 1089  | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 1018  | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 1018  | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 1031  | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 1067  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1067  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1067  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1067  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1067  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1067  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1067  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1067  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1067  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1067  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1067  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1067  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1067  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1067  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1067  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 1089  | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 1018  | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-1000GR_11] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 1000gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                                                        |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY              | PROVINCE | SUBJECT                        |
      | 80060 | 1434  | MASSAQUANO                | NA       | notifica analogica FSU         |
      | 60012 | 1527  | MONTERADO                 | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                    | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                      | BA       | notifica analogica RECAPITISTA |
      | 80013 | 1434  | CASAREA                   | NA       | notifica analogica RECAPITISTA |
      | 80123 | 1326  | NAPOLI                    | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                  | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE                | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                      | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                  | LT       | notifica analogica RECAPITISTA |

      | 96026 | 1470  | PORTOPALO DI CAPO PASSERO | SR       | notifica analogica RECAPITISTA |
      | 95056 | 1470  | SANT'AGATA LI BATTIATI    | CT       | notifica analogica RECAPITISTA |
      | 90010 | 1457  | ALTAVILLA MILICIA         | PA       | notifica analogica RECAPITISTA |
      | 88020 | 1527  | CORTALE                   | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 1457  | CAGNANO VARANO            | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                  | SA       | notifica analogica RECAPITISTA |
      | 90052 | 1457  | CERDA                     | PA       | notifica analogica RECAPITISTA |
      | 95059 | 1470  | LICODIA EUBEA             | CT       | notifica analogica RECAPITISTA |

      | 27063 | 1505  | MONTALTO PAVESE           | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1505  | BADESI                    | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1505  | BORTIGIADAS               | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1505  | SANT'ANTONIO DI GALLURA   | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1505  | DECIMOPUTZU               | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1505  | DOMUS DE MARIA            | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1505  | SILIQUA                   | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1505  | VALLERMOSA                | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1505  | VILLASPECIOSA             | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1505  | PIMENTEL                  | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1505  | SAMATZAI                  | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1505  | USSANA                    | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1505  | SEULO                     | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1505  | COLLARMELE                | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1505  | SEUI                      | OG       | notifica analogica RECAPITISTA |

      | 89040 | 1527  | BIANCO                    | RC       | notifica analogica RECAPITISTA |
      | 98069 | 1457  | SINAGRA                   | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-1001GR_12] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 1001gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                                                        |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 1522  | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 1629  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 1522  | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 1415  | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 95056 | 1562  | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 1546  | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 1629  | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 1546  | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 1546  | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 1562  | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 1603  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1603  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1603  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1603  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1603  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1603  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1603  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1603  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1603  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1603  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1603  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1603  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1603  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1603  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1603  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 1629  | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 1546  | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-2000GR_13] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 2000gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                                                        |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_300_PG;DOC_300_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 80060 | 2199  | MASSAQUANO              | NA       | notifica analogica FSU         |
      | 60012 | 2305  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 60123 | 513   | ANCONA                  | AN       | notifica analogica RECAPITISTA |
      | 70123 | 360   | BARI                    | BA       | notifica analogica RECAPITISTA |
      | 80013 | 2199  | CASAREA                 | NA       | notifica analogica RECAPITISTA |
      | 80123 | 2092  | NAPOLI                  | NA       | notifica analogica RECAPITISTA |
      | 83100 | 465   | AVELLINO                | AV       | notifica analogica RECAPITISTA |
      | 00012 | 571   | ALBUCCIONE              | RM       | notifica analogica RECAPITISTA |
      | 00118 | 471   | ROMA                    | RM       | notifica analogica RECAPITISTA |
      | 04100 | 502   | FOGLIANO                | LT       | notifica analogica RECAPITISTA |
      | 95056 | 2239  | SANT'AGATA LI BATTIATI  | CT       | notifica analogica RECAPITISTA |
      | 90010 | 2222  | ALTAVILLA MILICIA       | PA       | notifica analogica RECAPITISTA |
      | 88020 | 2305  | CORTALE                 | CZ       | notifica analogica RECAPITISTA |
      | 71010 | 2222  | CAGNANO VARANO          | FG       | notifica analogica RECAPITISTA |

      | 84022 | 527   | CAMPAGNA                | SA       | notifica analogica RECAPITISTA |
      | 90052 | 2222  | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 95059 | 2239  | LICODIA EUBEA           | CT       | notifica analogica RECAPITISTA |

      | 27063 | 2280  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 2280  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 2280  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 2280  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 2280  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 2280  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 2280  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 2280  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 2280  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 2280  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 2280  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 2280  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 2280  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 2280  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 2280  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 89040 | 2305  | BIANCO                  | RC       | notifica analogica RECAPITISTA |
      | 98069 | 2222  | SINAGRA                 | ME       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-20GR_14] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <STATE>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | COSTO | STATE      |
      | 1000  | MESSICO    |
      | 1000  | SUD AFRICA |
      | 1000  | OMAN       |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-21GR_15] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 21gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_5_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1216" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-50GR_16] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 50gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_8_PG;DOC_8_PG;              |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1233" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-51GR_17] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 51gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_8_PG;DOC_8_PG;DOC_1_PG      |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1339" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-100GR_18] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 100gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber               |
      | senderDenomination    | Comune di palermo                             |
      | physicalCommunication | AR_REGISTERED_LETTER                          |
      | feePolicy             | DELIVERY_MODE                                 |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1369" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-101GR_19] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 101gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber              |
      | senderDenomination    | Comune di palermo                            |
      | physicalCommunication | AR_REGISTERED_LETTER                         |
      | feePolicy             | DELIVERY_MODE                                |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1771" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-250GR_20] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 250gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1869" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-251GR_21] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 251gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2061" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-350GR_22] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 350gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                  |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2126" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-351GR_23] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 351gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                  |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2855" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-1000GR_24] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 1000gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "3294" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-1001GR_25] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 1001gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "4478" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-2000GR_26] (Gennaio) Invio notifica ZONE_2 e verifica calcolo del costo su raccomandata con peso = 2000gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_300_PG;DOC_300_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "5154" della notifica
    Examples:
      | state   |
      | MESSICO |
      | OMAN    |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-20GR_27] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "885" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-21GR_28] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 21gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_5_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1097" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-50GR_29] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 50gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_8_PG;DOC_8_PG;              |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1114" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-51GR_30] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 51gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_8_PG;DOC_8_PG;DOC_1_PG      |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1212" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-100GR_31] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 100gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber               |
      | senderDenomination    | Comune di palermo                             |
      | physicalCommunication | AR_REGISTERED_LETTER                          |
      | feePolicy             | DELIVERY_MODE                                 |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1243" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-101GR_32] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 101gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber              |
      | senderDenomination    | Comune di palermo                            |
      | physicalCommunication | AR_REGISTERED_LETTER                         |
      | feePolicy             | DELIVERY_MODE                                |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1439" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-250GR_33] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 250gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1538" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-251GR_34] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 251gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1676" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-350GR_35] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 350gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                  |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1740" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-351GR_36] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 351gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                  |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2191" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-1000GR_37] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 1000gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2630" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-1001GR_38] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 1001gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "3436" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-2000GR_39] (Gennaio) Invio notifica ZONE_1 e verifica calcolo del costo su raccomandata con peso = 2000gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_300_PG;DOC_300_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "4113" della notifica
    Examples:
      | state             |
      | ALBANIA           |
      | KOSOVO            |
      | BOSNIA-ERZEGOVINA |

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-20GR_40] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1053" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-21GR_41] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 21gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_5_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1311" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-50GR_42] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 50gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_8_PG;DOC_8_PG;              |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1328" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-51GR_43] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 51gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_8_PG;DOC_8_PG;DOC_1_PG      |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1474" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-100GR_44] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 100gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber               |
      | senderDenomination    | Comune di palermo                             |
      | physicalCommunication | AR_REGISTERED_LETTER                          |
      | feePolicy             | DELIVERY_MODE                                 |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1505" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-101GR_45] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 101gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber              |
      | senderDenomination    | Comune di palermo                            |
      | physicalCommunication | AR_REGISTERED_LETTER                         |
      | feePolicy             | DELIVERY_MODE                                |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1898" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-250GR_46] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 250gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1997" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-251GR_47] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 251gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2525" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-350GR_48] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 350gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                  |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "2590" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-351GR_49] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 351gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                  |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                             |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "3650" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-1000GR_50] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 1000gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "4089" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-1001GR_51] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 1001gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "5417" della notifica

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-2000GR_52] (Gennaio) Invio notifica ZONE_3 e verifica calcolo del costo su raccomandata con peso = 2000gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                                                  |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | AR_REGISTERED_LETTER                                                                             |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_300_PG;DOC_300_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | AUSTRALIA  |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "6093" della notifica


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-100GR_53] (Gennaio) Invio notifica ZONE_1 (test num.2) e verifica calcolo del costo su raccomandata con peso = 100gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber               |
      | senderDenomination    | Comune di palermo                             |
      | physicalCommunication | AR_REGISTERED_LETTER                          |
      | feePolicy             | DELIVERY_MODE                                 |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_1     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1243" della notifica
    Examples:
      | state              |
      | ALBANIA            |
      | MACEDONIA DEL NORD |

  @costoAnalogicoGennaio27
  Scenario: [CALCOLO-COSTO_AR-101GR_54] (Gennaio) Invio notifica ZONE_2 (test num.2) e verifica calcolo del costo su raccomandata con peso = 101gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber              |
      | senderDenomination    | Comune di palermo                            |
      | physicalCommunication | AR_REGISTERED_LETTER                         |
      | feePolicy             | DELIVERY_MODE                                |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | MESSICO    |
      | physicalAddress_zip     | ZONE_2     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1771" della notifica


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-250GR_55] (Gennaio) Invio notifica ZONE_3 (test num.2) e verifica calcolo del costo su raccomandata con peso = 250gr
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber                                 |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | AR_REGISTERED_LETTER                                            |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile         | NULL       |
      | physicalAddress_State   | <state>    |
      | physicalAddress_zip     | ZONE_3     |
      | physicalAddress_address | Via@ok_RIR |
      | payment_pagoPaForm      | NOALLEGATO |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "1997" della notifica
    Examples:
      | state       |
      | AUSTRALIA   |
      | MIDWAY      |
      | PHOENIX     |
      | SANTA CROCE |

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_AR-CAP_DISMESSO_1] (Gennaio) Invio notifica verso CAP dismesso su raccomandata AR e verifica rifiuto della notifica
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | AR_REGISTERED_LETTER            |
      | feePolicy             | DELIVERY_MODE                   |
      | document              | DOC_4_PG;                       |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_AR      |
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
