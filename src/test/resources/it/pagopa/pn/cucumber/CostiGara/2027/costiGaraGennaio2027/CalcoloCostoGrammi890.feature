Feature: calcolo costo notifica in base ai grammi con notifiche 890

  Background:
    Given viene rimossa se presente la pec di piattaforma di "Mario Gherkin"

  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-20GR_1] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso <= 20gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>             |
      | senderDenomination    | Comune di palermo     |
      | physicalCommunication | REGISTERED_LETTER_890 |
      | feePolicy             | DELIVERY_MODE         |
      | document              | DOC_4_PG;             |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1139  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1139  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1139  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 824   | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1177  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1198  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 35049 | 1198  | SANTA CATERINA D'ESTE   | PD       | notifica analogica RECAPITISTA |
      | 90052 | 1086  | CERDA                   | PA       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 17011 | 1139  | ALBISOLA CAPO           | SV       | notifica analogica RECAPITISTA |
      | 87020 | 1198  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |

      | 21009 | 1139  | BARDELLO                | VA       | notifica analogica RECAPITISTA |
      | 14027 | 1177  | TONENGO                 | AT       | notifica analogica RECAPITISTA |
      | 07011 | 1139  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1198  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1139  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1139  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1222  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1139  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1139  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1139  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1139  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1139  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1139  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1139  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1139  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1139  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1139  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1139  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1139  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1139  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1139  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1139  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1139  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1139  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1139  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1198  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1086  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-21GR_2] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 21gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>             |
      | senderDenomination    | Comune di palermo     |
      | physicalCommunication | REGISTERED_LETTER_890 |
      | feePolicy             | DELIVERY_MODE         |
      | document              | DOC_5_PG;             |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1249  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1249  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1249  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 900   | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1290  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1313  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |

      | 11100 | 1171  | AOSTA                   | AO       | notifica analogica RECAPITISTA |
      | 87020 | 1313  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1249  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1313  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1249  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1249  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1340  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1249  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1249  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1249  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1249  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1249  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1249  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1249  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1249  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1249  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1249  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1249  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1249  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1249  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1249  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1249  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1249  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1249  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1249  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1313  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1188  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-50GR_3] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 50gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>             |
      | senderDenomination    | Comune di palermo     |
      | physicalCommunication | REGISTERED_LETTER_890 |
      | feePolicy             | DELIVERY_MODE         |
      | document              | DOC_8_PG;DOC_8_PG;    |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1266  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1266  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1266  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 917   | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1307  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1330  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 90054 | 1205  | GERACI SICULO           | PA       | notifica analogica RECAPITISTA |
      | 88071 | 1330  | STALETTI                | CZ       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |

      | 38097 | 1330  | TERRE D'ADIGE           | TN       | notifica analogica RECAPITISTA |
      | 87020 | 1330  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1266  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1330  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1266  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1266  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1357  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1266  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1266  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1266  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1266  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1266  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1266  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1266  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1266  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1266  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1266  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1266  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1266  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1266  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1266  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1266  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1266  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1266  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1266  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1330  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1205  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-51GR_4] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 51gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                  |
      | senderDenomination    | Comune di palermo          |
      | physicalCommunication | REGISTERED_LETTER_890      |
      | feePolicy             | DELIVERY_MODE              |
      | document              | DOC_8_PG;DOC_8_PG;DOC_1_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1270  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1270  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1270  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 920   | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1311  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1334  | MONTERADO               | AN       | notifica analogica RECAPITISTA |

      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 87020 | 1334  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1270  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1334  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1270  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1270  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1360  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1270  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1270  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1270  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1270  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1270  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1270  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1270  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1270  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1270  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1270  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1270  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1270  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1270  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1270  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1270  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1270  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1270  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1270  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1334  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1209  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-100GR_5] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 100gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                     |
      | senderDenomination    | Comune di palermo                             |
      | physicalCommunication | REGISTERED_LETTER_890                         |
      | feePolicy             | DELIVERY_MODE                                 |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG; |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1300  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1300  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1300  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 951   | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1341  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1364  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 90072 | 1272  | ALTOFONTE               | PA       | notifica analogica RECAPITISTA |

      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 87020 | 1364  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1300  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1364  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1300  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1300  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1391  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1300  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1300  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1300  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1300  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1300  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1300  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1300  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1300  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1300  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1300  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1300  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1300  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1300  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1300  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1300  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1300  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1300  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1300  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1364  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1239  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-101GR_6] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 101gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                    |
      | senderDenomination    | Comune di palermo                            |
      | physicalCommunication | REGISTERED_LETTER_890                        |
      | feePolicy             | DELIVERY_MODE                                |
      | document              | DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1394  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1394  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1394  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1016  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1438  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1465  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |

      | 86081 | 1492  | AGNONE                  | IS       | notifica analogica RECAPITISTA |
      | 87020 | 1465  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1394  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1465  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1394  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1394  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1492  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1394  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1394  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1394  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1394  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1394  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1394  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1394  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1394  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1394  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1394  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1394  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1394  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1394  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1394  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1394  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1394  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1394  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1394  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1465  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1329  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-250GR_7] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 250gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                       |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | REGISTERED_LETTER_890                                           |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1493  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1493  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1493  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1115  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1537  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1563  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 90082 | 1427  | SANTA CRISTINA GELA     | PA       | notifica analogica RECAPITISTA |

      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 87020 | 1563  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1493  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1563  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1493  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1493  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1591  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1493  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1493  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1493  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1493  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1493  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1493  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1493  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1493  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1493  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1493  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1493  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1493  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1493  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1493  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1493  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1493  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1493  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1493  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1563  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1427  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-251GR_8] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 251gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                       |
      | senderDenomination    | Comune di palermo                                               |
      | physicalCommunication | REGISTERED_LETTER_890                                           |
      | feePolicy             | DELIVERY_MODE                                                   |
      | document              | DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1496  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1496  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1496  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1118  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1540  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1567  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |

      | 34129 | 1192  | TRIESTE                 | TS       | notifica analogica RECAPITISTA |
      | 87020 | 1567  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1496  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1567  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1496  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1496  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1594  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1496  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1496  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1496  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1496  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1496  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1496  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1496  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1496  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1496  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1496  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1496  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1496  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1496  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1496  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1496  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1496  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1496  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1496  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1567  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1431  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-350GR_9] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 350gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                        |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | REGISTERED_LETTER_890                                            |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_4_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1561  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1561  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1561  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1183  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1605  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1631  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 94028 | 1530  | VILLAROSA               | EN       | notifica analogica RECAPITISTA |

      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 87020 | 1631  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1561  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1631  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1561  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1561  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1659  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1561  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1561  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1561  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1561  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1561  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1561  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1561  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1561  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1561  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1561  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1561  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1561  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1561  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1561  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1561  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1561  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1561  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1561  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1631  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1495  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-351GR_10] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 351gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                        |
      | senderDenomination    | Comune di palermo                                                |
      | physicalCommunication | REGISTERED_LETTER_890                                            |
      | feePolicy             | DELIVERY_MODE                                                    |
      | document              | DOC_50_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 1685  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 1685  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 1685  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1268  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 1734  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 1762  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 19126 | 1133  | LA SPEZIA               | SP       | notifica analogica RECAPITISTA |
      | 87020 | 1762  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 1685  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 1762  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 1685  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 1685  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 1793  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 1685  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 1685  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 1685  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 1685  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 1685  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 1685  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 1685  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 1685  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 1685  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 1685  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 1685  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 1685  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 1685  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 1685  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 1685  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 1685  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 1685  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 1685  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 1762  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 1612  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-1000GR_11] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 1000gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                                                        |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | REGISTERED_LETTER_890                                                                            |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_6_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 2124  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 2124  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 2124  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1707  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 2172  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 2201  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 95055 | 2089  | SAN PIETRO CLARENZA     | CT       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 87020 | 2201  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 2124  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 2201  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 2124  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 2124  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 2231  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 2124  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 2124  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 2124  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 2124  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 2124  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 2124  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 2124  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 2124  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 2124  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 2124  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 2124  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 2124  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 2124  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 2124  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 2124  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 2124  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 2124  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 2124  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 2201  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 2050  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-1001GR_12] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 1001gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                                                        |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | REGISTERED_LETTER_890                                                                            |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_100_PG;DOC_100_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_7_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 2127  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 2127  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 2127  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 1710  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 2176  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 2204  | MONTERADO               | AN       | notifica analogica RECAPITISTA |

      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |
      | 87020 | 2204  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 2127  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 2204  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 2127  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 2127  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 2235  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 2127  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 2127  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 2127  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 2127  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 2127  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 2127  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 2127  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 2127  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 2127  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 2127  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 2127  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 2127  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 2127  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 2127  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 2127  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 2127  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 2127  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 2127  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 2204  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 2054  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |


  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-2000GR_13] (Gennaio) Invio notifica e verifica calcolo del costo su raccomandata con peso = 2000gr
    Given viene generata una nuova notifica
      | subject               | <SUBJECT>                                                                                        |
      | senderDenomination    | Comune di palermo                                                                                |
      | physicalCommunication | REGISTERED_LETTER_890                                                                            |
      | feePolicy             | DELIVERY_MODE                                                                                    |
      | document              | DOC_300_PG;DOC_300_PG;DOC_100_PG;DOC_50_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_8_PG;DOC_5_PG |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
      | physicalAddress_municipality | <MUNICIPALITY> |
      | physicalAddress_province     | <PROVINCE>     |
      | physicalAddress_zip          | <CAP>          |
      | payment_pagoPaForm           | NOALLEGATO     |
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi "ACCEPTED"
    And vengono letti gli eventi fino all'elemento di timeline della notifica "SEND_ANALOG_DOMICILE"
    And viene verificato il costo = "<COSTO>" della notifica
    Examples:
      | CAP   | COSTO | MUNICIPALITY            | PROVINCE | SUBJECT                        |
      | 05010 | 2804  | COLLELUNGO              | TR       | notifica analogica FSU         |
      | 06031 | 2804  | BEVAGNA                 | PG       | notifica analogica RECAPITISTA |
      | 64011 | 1133  | ALBA ADRIATICA          | TE       | notifica analogica RECAPITISTA |
      | 00010 | 2804  | CASAPE                  | RM       | notifica analogica RECAPITISTA |
      | 70010 | 2387  | ADELFIA                 | BA       | notifica analogica RECAPITISTA |
      | 10010 | 2852  | ANDRATE                 | TO       | notifica analogica RECAPITISTA |
      | 60012 | 2881  | MONTERADO               | AN       | notifica analogica RECAPITISTA |
      | 06012 | 1133  | CERBARA                 | PG       | notifica analogica RECAPITISTA |

      | 09121 | 1133  | CAGLIARI                | CA       | notifica analogica RECAPITISTA |
      | 87020 | 2881  | ACQUAPPESA              | CS       | notifica analogica RECAPITISTA |
      | 07011 | 2804  | BONO                    | SS       | notifica analogica RECAPITISTA |
      | 33012 | 2881  | SAPPADA                 | UD       | notifica analogica RECAPITISTA |
      | 06022 | 1133  | FOSSATO DI VICO         | PG       | notifica analogica RECAPITISTA |
      | 09050 | 2804  | PULA                    | CA       | notifica analogica RECAPITISTA |
      | 67020 | 2804  | ACCIANO                 | AQ       | notifica analogica RECAPITISTA |
      | 86020 | 2911  | CAMPOCHIARO             | CB       | notifica analogica RECAPITISTA |

      | 06029 | 2804  | VALFABBRICA             | PG       | notifica analogica RECAPITISTA |
      | 06053 | 2804  | DERUTA                  | PG       | notifica analogica RECAPITISTA |
      | 06134 | 1133  | PERUGIA                 | PG       | notifica analogica RECAPITISTA |
      | 09045 | 2804  | QUARTU SANT'ELENA       | CA       | notifica analogica RECAPITISTA |

      | 27063 | 2804  | MONTALTO PAVESE         | PV       | notifica analogica RECAPITISTA |
      | 07053 | 2804  | BADESI                  | OT       | notifica analogica RECAPITISTA |
      | 07054 | 2804  | BORTIGIADAS             | OT       | notifica analogica RECAPITISTA |
      | 07055 | 2804  | SANT'ANTONIO DI GALLURA | OT       | notifica analogica RECAPITISTA |
      | 09001 | 2804  | DECIMOPUTZU             | CA       | notifica analogica RECAPITISTA |
      | 09002 | 2804  | DOMUS DE MARIA          | CA       | notifica analogica RECAPITISTA |
      | 09003 | 2804  | SILIQUA                 | CA       | notifica analogica RECAPITISTA |
      | 09004 | 2804  | VALLERMOSA              | CA       | notifica analogica RECAPITISTA |
      | 09005 | 2804  | VILLASPECIOSA           | CA       | notifica analogica RECAPITISTA |
      | 09006 | 2804  | PIMENTEL                | CA       | notifica analogica RECAPITISTA |
      | 09007 | 2804  | SAMATZAI                | CA       | notifica analogica RECAPITISTA |
      | 09008 | 2804  | USSANA                  | CA       | notifica analogica RECAPITISTA |
      | 08014 | 2804  | SEULO                   | NU       | notifica analogica RECAPITISTA |

      | 67071 | 2804  | COLLARMELE              | AQ       | notifica analogica RECAPITISTA |
      | 08051 | 2804  | SEUI                    | OG       | notifica analogica RECAPITISTA |

      | 39045 | 2881  | FORTEZZA                | BZ       | notifica analogica RECAPITISTA |
      | 83020 | 2730  | AIELLO DEL SABATO       | AV       | notifica analogica RECAPITISTA |





  @costoAnalogicoGennaio27
  Scenario Outline: [CALCOLO-COSTO_890-CAP_DISMESSO_1] (Gennaio) Invio notifica verso CAP dismesso su raccomandata 890 e verifica rifiuto della notifica
    Given viene generata una nuova notifica
      | subject               | notifica analogica con cucumber |
      | senderDenomination    | Comune di palermo               |
      | physicalCommunication | REGISTERED_LETTER_890            |
      | feePolicy             | DELIVERY_MODE                    |
      | document              | DOC_4_PG;                        |
    And destinatario Mario Gherkin e:
      | digitalDomicile              | NULL           |
      | physicalAddress_address      | Via@ok_890     |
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
