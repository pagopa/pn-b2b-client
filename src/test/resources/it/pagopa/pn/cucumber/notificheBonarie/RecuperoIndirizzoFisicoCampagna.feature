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
  # CampAnalogicOnlySender       -> invio cartaceo, indirizzo fisico solo dall'ente (ONLY_SENDER)
  # CampAnalogicSenderRegistries -> invio cartaceo, prima l'indirizzo dell'ente, poi i registri nazionali (SENDER_REGISTRIES)
  # CampAnalogicRegistriesSender -> invio cartaceo, prima i registri nazionali, poi l'indirizzo dell'ente (REGISTRIES_SENDER)
  # CampAnalogic                 -> invio cartaceo, nessuna configurazione dell'indirizzo fisico
  # FattOrd                      -> solo invio digitale
# ***********************************************

  Background:
    Given l'ente "Comune_Multi" ha le campagne di prova con invio cartaceo:
      | campagna                     | politica          |
      | CampAnalogicOnlySender       | ONLY_SENDER       |
      | CampAnalogicSenderRegistries | SENDER_REGISTRIES |
      | CampAnalogicRegistriesSender | REGISTRIES_SENDER |


# ***********************************************
# **** 1 - Controlli all'invio della notifica bonaria
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_1] Come ente mittente invio una notifica bonaria verso PF senza indirizzo fisico su una campagna che usa solo l'indirizzo dell'ente e ricevo errore
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicOnlySender                 |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}               |
      | messageId        | ${NEW-IT}                              |
    When l'invio della notifica bonaria fallisce
    Then si riceve errore 400

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_2] Come ente mittente invio una notifica bonaria verso PF senza indirizzo fisico su una campagna che usa prima l'indirizzo dell'ente e il servizio utilizzerà quello dei registri nazionali
    Given l'ente "Comune_1" ha le campagne di prova con invio cartaceo:
      | campagna                     | politica          |
      | CampAnalogicSenderRegistries | SENDER_REGISTRIES |
    And l'ente mittente "Comune_1" compila una notifica bonaria con i seguenti dati:
      | campaignId       | CampAnalogicSenderRegistries           |
      | recipientType    | PF                                     |
      | taxId            | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}               |
      | messageId        | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then si attende che venga prodotto l'elemento "PUBLIC_REGISTRY_VALIDATION_RESPONSE" della notifica bonaria
    And la notifica bonaria è spedita all'indirizzo restituito dai registri
    And su data-vault l'indirizzo della notifica bonaria è quello restituito dai registri

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_01_3] Come ente mittente invio una notifica bonaria verso PF su una campagna solo digitale e il servizio non cerca nessun indirizzo fisico
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId       | FattOrd                   |
      | recipientType    | PF                        |
      | taxId            | ${Mario Cucumber}         |
      | digitalDomicile  | testpagopa1@pec.pagopa.it |
      | physical_address | ${PHYSICAL_ADDRESS_NULL}  |
      | messageId        | ${NEW-IT}                 |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then non è presente l'elemento "PUBLIC_REGISTRY_VALIDATION_CALL" della notifica bonaria
    And non è presente l'elemento "VALIDATE_NORMALIZE_ADDRESSES_REQUEST" della notifica bonaria
    And non è presente l'elemento "NORMALIZE_ADDRESS_FAILURE" della notifica bonaria


# ***********************************************
# **** 2 - Campagna con indirizzo fisico solo dall'ente (ONLY_SENDER)
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_02_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico valido e il servizio utilizzerà quello senza interrogare i registri nazionali
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicOnlySender                 |
      | recipientType | PF                                     |
      | taxId         | ${Utenza con Indirizzo Valido da ANPR} |
      | messageId     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then si attende che venga prodotto l'elemento "VALIDATE_NORMALIZE_ADDRESSES_REQUEST" della notifica bonaria con dettagli
      | details_addressSource | SPECIAL |
    And non è presente l'elemento "PUBLIC_REGISTRY_VALIDATION_CALL" della notifica bonaria
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_02_2] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile e la notifica viene rifiutata senza interrogare i registri nazionali
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId                    | CampAnalogicOnlySender                 |
      | recipientType                 | PF                                     |
      | taxId                         | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address_zip          | 80100                                  |
      | physical_address_municipality | Bologn                                 |
      | physical_address_province     | RM                                     |
      | physical_address_state        | Becok                                  |
      | physical_address_address      | Q1                                     |
      | physical_address_details      | NULL                                   |
      | messageId                     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "SPECIAL" riporta l'indirizzo indicato dall'ente
    And non è presente l'elemento "PUBLIC_REGISTRY_VALIDATION_CALL" della notifica bonaria


# ***********************************************
# **** 3 - Campagna con prima l'indirizzo dell'ente, poi i registri nazionali (SENDER_REGISTRIES)
# ***********************************************

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_1] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico valido e il servizio utilizzerà quello senza interrogare i registri nazionali
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId    | CampAnalogicSenderRegistries           |
      | recipientType | PF                                     |
      | taxId         | ${Utenza con Indirizzo Valido da ANPR} |
      | messageId     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then non è presente l'elemento "PUBLIC_REGISTRY_VALIDATION_CALL" della notifica bonaria
    And l'elemento "VALIDATE_NORMALIZE_ADDRESSES_REQUEST" della notifica bonaria compare 1 volte
    And la notifica bonaria è spedita all'indirizzo indicato dall'ente
    And su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_2] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile e il servizio utilizzerà quello di ANPR
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId                    | CampAnalogicSenderRegistries           |
      | recipientType                 | PF                                     |
      | taxId                         | ${Utenza con Indirizzo Valido da ANPR} |
      | physical_address_zip          | 80100                                  |
      | physical_address_municipality | Bologn                                 |
      | physical_address_province     | RM                                     |
      | physical_address_state        | Becok                                  |
      | physical_address_address      | Q1                                     |
      | physical_address_details      | NULL                                   |
      | messageId                     | ${NEW-IT}                              |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "SPECIAL" riporta l'indirizzo indicato dall'ente
    And si attende che venga prodotto l'elemento "VALIDATE_NORMALIZE_ADDRESSES_REQUEST" della notifica bonaria con dettagli
      | details_addressSource | GENERAL |
    And l'elemento "VALIDATE_NORMALIZE_ADDRESSES_REQUEST" della notifica bonaria compare 2 volte
    And l'elemento "NORMALIZED_ADDRESS" della notifica bonaria compare 1 volte
    And la notifica bonaria è spedita all'indirizzo restituito dai registri
    And su data-vault l'indirizzo della notifica bonaria è quello restituito dai registri

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PG_03_3] Come ente mittente invio una notifica bonaria verso PG con un indirizzo fisico non postalizzabile e il servizio utilizzerà quello del Registro Imprese
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId                    | CampAnalogicSenderRegistries       |
      | recipientType                 | PG                                 |
      | taxId                         | ${PG censita sul Registro Imprese} |
      | physical_address_zip          | 80100                              |
      | physical_address_municipality | Bologn                             |
      | physical_address_province     | RM                                 |
      | physical_address_state        | Becok                              |
      | physical_address_address      | Q1                                 |
      | physical_address_details      | NULL                               |
      | messageId                     | ${NEW-IT}                          |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "ACCEPTED"
    Then l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "SPECIAL" riporta l'indirizzo indicato dall'ente
    And l'elemento "NORMALIZED_ADDRESS" della notifica bonaria compare 1 volte
    And la notifica bonaria è spedita all'indirizzo restituito dai registri
    And su data-vault l'indirizzo della notifica bonaria è quello restituito dai registri

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_4] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, anche quello dei registri nazionali non è postalizzabile e la notifica viene rifiutata
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId                    | CampAnalogicSenderRegistries |
      | recipientType                 | PF                           |
      | taxId                         | ${Utenza con Errore D01}     |
      | physical_address_zip          | 80100                        |
      | physical_address_municipality | Bologn                       |
      | physical_address_province     | RM                           |
      | physical_address_state        | Becok                        |
      | physical_address_address      | Q1                           |
      | physical_address_details      | NULL                         |
      | messageId                     | ${NEW-IT}                    |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "SPECIAL" riporta l'indirizzo indicato dall'ente
    And l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "GENERAL" riporta l'indirizzo restituito dai registri

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_5] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, i registri nazionali non hanno un indirizzo e la notifica viene rifiutata
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId                    | CampAnalogicSenderRegistries                     |
      | recipientType                 | PF                                               |
      | taxId                         | ${Utenza senza indirizzo sui registri nazionali} |
      | physical_address_zip          | 80100                                            |
      | physical_address_municipality | Bologn                                           |
      | physical_address_province     | RM                                               |
      | physical_address_state        | Becok                                            |
      | physical_address_address      | Q1                                               |
      | physical_address_details      | NULL                                             |
      | messageId                     | ${NEW-IT}                                        |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "SPECIAL" riporta l'indirizzo indicato dall'ente
    And si attende che venga prodotto l'elemento "PUBLIC_REGISTRY_VALIDATION_RESPONSE" della notifica bonaria
    And non è presente l'elemento "VALIDATE_NORMALIZE_ADDRESSES_REQUEST" della notifica bonaria con dettagli
      | details_addressSource | GENERAL |

  @recuperoIndirizzoFisicoCampagna @work-item:QA-20160
  Scenario: [NOTIFICHE_BONARIE_INDIRIZZO_FISICO_PF_03_6] Come ente mittente invio una notifica bonaria verso PF con un indirizzo fisico non postalizzabile, i registri nazionali sono in errore e la notifica viene rifiutata
    Given l'ente mittente "Comune_Multi" compila una notifica bonaria con i seguenti dati:
      | campaignId                    | CampAnalogicSenderRegistries |
      | recipientType                 | PF                           |
      | taxId                         | ${Utenza con errore di ANPR} |
      | physical_address_zip          | 80100                        |
      | physical_address_municipality | Bologn                       |
      | physical_address_province     | RM                           |
      | physical_address_state        | Becok                        |
      | physical_address_address      | Q1                           |
      | physical_address_details      | NULL                         |
      | messageId                     | ${NEW-IT}                    |
    When viene inviata una nuova notifica bonaria e si attende che vada in stato "REFUSED"
    Then l'elemento "NORMALIZE_ADDRESS_FAILURE" della fonte "SPECIAL" riporta l'indirizzo indicato dall'ente
    And l'elemento "PUBLIC_REGISTRY_VALIDATION_RESPONSE" della notifica bonaria riporta l'errore dei registri
