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
