Feature: Recupero dell'indirizzo fisico di una notifica bonaria secondo la configurazione della campagna.

  # ***********************************************
  #
  # Annotazioni e configurazioni
  #
  # @recuperoIndirizzoFisicoCampagna -> scenari sul recupero dell'indirizzo fisico per le campagne con invio cartaceo
  #
  # ***********************************************

# ***********************************************
# **** CAMPAGNE:
  # CampAnalogicOnlySender       -> invio cartaceo, indirizzo fisico solo dall'ente
  # CampAnalogicSenderRegistries -> invio cartaceo, prima l'indirizzo dell'ente, poi i registri nazionali
  # CampAnalogicRegistriesSender -> invio cartaceo, prima i registri nazionali, poi l'indirizzo dell'ente
  # CampAnalogic                 -> invio cartaceo, nessuna configurazione dell'indirizzo fisico
  # FattOrd                      -> solo invio digitale
  # CampDigitalOnlySender        -> solo invio digitale, indirizzo fisico solo dall'ente
# ***********************************************


# ***********************************************
# **** 1 - Notifica bonaria senza indirizzo fisico dell'ente
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_1] Come ente mittente invio una notifica bonaria verso PF senza indirizzo fisico su una campagna che usa solo l'indirizzo dell'ente e la notifica viene rifiutata senza interrogare i registri nazionali
    Given la campagna "CampAnalogicOnlySender" del "Comune_Multi" cerca l'indirizzo fisico solo tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicOnlySender                 |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}               |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then non c'è nessun tentativo di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_2] Come ente mittente invio una notifica bonaria verso PF senza indirizzo fisico su una campagna che usa prima l'indirizzo dell'ente e il servizio utilizzerà quello dei registri nazionali
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries           |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}               |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "ANPR"
    And su data-vault l'indirizzo della notifica bonaria è quello restituito dai registri nazionali

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_3] Come ente mittente invio una notifica bonaria verso PF su una campagna solo digitale e il servizio non cerca nessun indirizzo fisico
    Given la campagna "FattOrd" del "Comune_Multi" prevede solo l'invio digitale
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | FattOrd                   |
      | recipientType    | PF                        |
      | taxId            | ${Mario Cucumber}         |
      | digitalDomicile  | testpagopa1@pec.pagopa.it |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}  |
      | messageId        | ${NEW-IT}                 |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then non c'è nessun tentativo di recupero dell'indirizzo fisico

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_4] Come ente mittente invio una notifica bonaria verso PF senza indirizzo fisico su una campagna solo digitale che usa solo l'indirizzo dell'ente e la configurazione dell'indirizzo fisico viene ignorata
    Given la campagna "CampDigitalOnlySender" del "Comune_Multi" prevede solo l'invio digitale
    And la campagna "CampDigitalOnlySender" del "Comune_Multi" cerca l'indirizzo fisico solo tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampDigitalOnlySender     |
      | recipientType    | PF                        |
      | taxId            | ${Mario Cucumber}         |
      | digitalDomicile  | testpagopa1@pec.pagopa.it |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}  |
      | messageId        | ${NEW-IT}                 |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then non c'è nessun tentativo di recupero dell'indirizzo fisico


# ***********************************************
# **** 2 - Campagna con indirizzo fisico solo dall'ente
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_02_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico valido e il servizio utilizzerà quello senza interrogare i registri nazionali
    Given la campagna "CampAnalogicOnlySender" del "Comune_Multi" cerca l'indirizzo fisico solo tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicOnlySender                 |
      | recipientType | PF                                     |
      | taxId         | ${Utenza con Indirizzo Valido da ANPR} |
      | messageId     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'indirizzo fisico indicato dall'ente viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "MITTENTE"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_02_2] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile e la notifica viene rifiutata senza interrogare i registri nazionali
    Given la campagna "CampAnalogicOnlySender" del "Comune_Multi" cerca l'indirizzo fisico solo tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicOnlySender                 |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE}      |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente


# ***********************************************
# **** 3 - Campagna con prima l'indirizzo dell'ente, poi i registri nazionali
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico valido e il servizio utilizzerà quello senza interrogare i registri nazionali
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicSenderRegistries           |
      | recipientType | PF                                     |
      | taxId         | ${Utenza con Indirizzo Valido da ANPR} |
      | messageId     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'indirizzo fisico indicato dall'ente viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "MITTENTE"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_2] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile e il servizio utilizzerà quello di ANPR
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries           |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE}      |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "ANPR"
    And su data-vault l'indirizzo indicato dall'ente è stato sostituito da quello restituito dai registri nazionali

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PG_03_3] Come ente mittente invio una notifica bonaria verso PG con un indirizzo fisico non postalizzabile e il servizio utilizzerà quello del Registro Imprese
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries       |
      | recipientType    | PG                                 |
      | taxId            | ${PG censita sul Registro Imprese} |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE}  |
      | messageId        | ${NEW-IT}                          |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "REGISTRO_IMPRESE"
    And su data-vault l'indirizzo indicato dall'ente è stato sostituito da quello restituito dai registri nazionali

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_4] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, anche quello dei registri nazionali non è postalizzabile e la notifica viene rifiutata
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries      |
      | recipientType    | PF                                |
      | taxId            | ${Utenza con Errore D01}          |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE} |
      | messageId        | ${NEW-IT}                         |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And i registri nazionali vengono interrogati e il loro indirizzo fisico viene scartato perché non postalizzabile
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_5] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, i registri nazionali non hanno un indirizzo e la notifica viene rifiutata
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries                     |
      | recipientType    | PF                                               |
      | taxId            | ${Utenza senza indirizzo sui registri nazionali} |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE}                |
      | messageId        | ${NEW-IT}                                        |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And i registri nazionali vengono interrogati ma non hanno un indirizzo fisico
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_6] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, i registri nazionali sono in errore e la notifica viene rifiutata
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries      |
      | recipientType    | PF                                |
      | taxId            | ${Utenza con errore di ANPR}      |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE} |
      | messageId        | ${NEW-IT}                         |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And i registri nazionali vengono interrogati ma rispondono con un errore
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente


# ***********************************************
# **** 4 - Campagna con prima i registri nazionali, poi l'indirizzo dell'ente
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_04_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico e il servizio utilizzerà quello dei registri nazionali senza verificare quello dell'ente
    Given la campagna "CampAnalogicRegistriesSender" del "Comune_Multi" cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicRegistriesSender           |
      | recipientType | PF                                     |
      | taxId         | ${Utenza con Indirizzo Valido da ANPR} |
      | messageId     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "ANPR"
    And su data-vault l'indirizzo indicato dall'ente è stato sostituito da quello restituito dai registri nazionali

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_04_2] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico, i registri nazionali non hanno un indirizzo e il servizio utilizzerà quello dell'ente
    Given la campagna "CampAnalogicRegistriesSender" del "Comune_Multi" cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicRegistriesSender                     |
      | recipientType | PF                                               |
      | taxId         | ${Utenza senza indirizzo sui registri nazionali} |
      | messageId     | ${NEW-IT}                                        |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then i registri nazionali vengono interrogati ma non hanno un indirizzo fisico
    And l'indirizzo fisico indicato dall'ente viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "MITTENTE"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_04_3] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico, quello dei registri nazionali non è postalizzabile e il servizio utilizzerà quello dell'ente
    Given la campagna "CampAnalogicRegistriesSender" del "Comune_Multi" cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicRegistriesSender |
      | recipientType | PF                           |
      | taxId         | ${Utenza con Errore D01}     |
      | messageId     | ${NEW-IT}                    |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then i registri nazionali vengono interrogati e il loro indirizzo fisico viene scartato perché non postalizzabile
    And l'indirizzo fisico indicato dall'ente viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "MITTENTE"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_04_4] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico, i registri nazionali sono in errore e il servizio utilizzerà quello dell'ente
    Given la campagna "CampAnalogicRegistriesSender" del "Comune_Multi" cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicRegistriesSender |
      | recipientType | PF                           |
      | taxId         | ${Utenza con errore di ANPR} |
      | messageId     | ${NEW-IT}                    |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then i registri nazionali vengono interrogati ma rispondono con un errore
    And l'indirizzo fisico indicato dall'ente viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "MITTENTE"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_04_5] Come ente mittente invio una notifica bonaria verso PF senza indirizzo fisico, i registri nazionali non hanno un indirizzo e la notifica viene rifiutata
    Given la campagna "CampAnalogicRegistriesSender" del "Comune_Multi" cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicRegistriesSender                     |
      | recipientType    | PF                                               |
      | taxId            | ${Utenza senza indirizzo sui registri nazionali} |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}                         |
      | messageId        | ${NEW-IT}                                        |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then i registri nazionali vengono interrogati ma non hanno un indirizzo fisico
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_04_6] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, anche quello dei registri nazionali non è postalizzabile e la notifica viene rifiutata
    Given la campagna "CampAnalogicRegistriesSender" del "Comune_Multi" cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicRegistriesSender      |
      | recipientType    | PF                                |
      | taxId            | ${Utenza con Errore D01}          |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE} |
      | messageId        | ${NEW-IT}                         |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then i registri nazionali vengono interrogati e il loro indirizzo fisico viene scartato perché non postalizzabile
    And l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è stata rifiutata per l'errore: "PHYSICAL_ADDRESS_VALIDATION"
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente


# ***********************************************
# **** 5 - Campagna senza configurazione dell'indirizzo fisico
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_05_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile su una campagna senza configurazione e il servizio utilizzerà quello dei registri nazionali
    Given la campagna "CampAnalogic" del "Comune_Multi" non specifica dove cercare l'indirizzo fisico
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogic                           |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE}      |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile
    And i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "ANPR"
    And su data-vault l'indirizzo indicato dall'ente è stato sostituito da quello restituito dai registri nazionali


# ***********************************************
# **** 6 - Eventi dello stream
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @cleanWebhook @webhook3 @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_06_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile e ricevo sullo stream gli eventi della sostituzione con l'indirizzo dei registri nazionali
    Given la campagna "CampAnalogicSenderRegistries" del "Comune_Multi" cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali
    And si predispone 1 nuovo stream denominato "stream-test" con eventType "TIMELINE" con versione "V30"
    And allo stream versione "V30" si setta il campo communicationType a "INFORMAL"
    And Viene creata una nuova apiKey per il comune "Comune_Multi" senza gruppo
    And viene impostata l'apikey appena generata
    And viene aggiornata la apiKey utilizzata per gli stream
    And si crea il nuovo stream per il "Comune_Multi" con versione "V30"
    And l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries           |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_UNDELIVERABLE}      |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then vengono letti gli eventi dello stream del "Comune_Multi" fino all'elemento di timeline "NORMALIZE_ADDRESS_FAILURE" con la versione "V30"
    And vengono letti gli eventi dello stream del "Comune_Multi" fino all'elemento di timeline "NORMALIZED_ADDRESS" con la versione "V30"
    And viene modificato lo stato dell'apiKey in "BLOCK"
    And l'apiKey viene cancellata


# ***********************************************
# **** 7 - Ente non abilitato in precedenza alla ricerca sui registri nazionali
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_07_1] Come ente mittente non abilitato in precedenza alla ricerca sui registri nazionali invio una notifica bonaria verso PF senza indirizzo fisico e il servizio utilizzerà quello dei registri nazionali
    Given la campagna "CampAnalogic" del "Comune_Root" non specifica dove cercare l'indirizzo fisico
    And l'ente mittente "Comune_Root" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogic                           |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}               |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato
    And non ci sono altri tentativi di recupero dell'indirizzo fisico
    And la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali
    And l'invio cartaceo della comunicazione bonaria del destinatario 0 riporta come fonte dell'indirizzo "ANPR"
    And su data-vault l'indirizzo della notifica bonaria è quello restituito dai registri nazionali
