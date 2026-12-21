# INSERT_MOCK_CAPACITIES per pool di prodotti: un record per prodotto con l'intero pool in products, validazione
# dell'intero file prima di scrivere (nessuna scrittura parziale), flusso mock con pool ibridi e pulizia DELETE_DATA.
# I file MockCapacity_*.csv devono essere presenti sul bucket usato da INSERT_MOCK_CAPACITIES (come MockCapacity_v3.csv).
# I singoli record di pn-PaperDeliveryDriverCapacitiesMock sono letti su DynamoDB: GET_DECLARED_CAPACITY li restituisce normalizzati per pool.
# Scenari sequenziali (DelayerCapacityPoolMockTest): ognuno elimina e ricrea le stesse tabelle mock.

@delayerPoolMock
Feature: Delayer — capacità mock per pool di prodotti

  Background:
    Given vengono eliminate e ricreate le tabelle mock tramite DELETE_MOCK_TABLES
    And la tabella "pn-PaperDeliveryDriverCapacitiesMock" non contiene alcun record

  @work-item:QA-20159
  Scenario: [DELAYER-POOL-MOCK-1] Verifica che una riga con pool condiviso generi un record per prodotto con products completo
    Si caricano le capacità mock di poolIbridoP13 (pool 890 e AR,RS su P13, CAP1_P13 e CAP2_P13).
    Si verifica che ogni riga venga esplosa in un record per prodotto (pk con suffisso ~prodotto) e che ogni record
    conservi in products l'intero pool: 9 record in tutto (1 + 2 per la provincia e per ciascun CAP).

    When vengono caricate le capacità dei recapitisti mock tramite il file "MockCapacity_pool_ibrido.csv"
    Then nella tabella "pn-PaperDeliveryDriverCapacitiesMock" esistono i seguenti record di capacità dichiarata:
      | pkSuffix                   | products | capacity | peakCapacity |
      | ~poolIbridoP13~P13~890     | 890      | 10       | 10           |
      | ~poolIbridoP13~P13~AR      | AR,RS    | 10       | 10           |
      | ~poolIbridoP13~P13~RS      | AR,RS    | 10       | 10           |
      | ~poolIbridoP13~CAP1_P13~AR | AR,RS    | 5        | 5            |
      | ~poolIbridoP13~CAP1_P13~RS | AR,RS    | 5        | 5            |
    And la tabella "pn-PaperDeliveryDriverCapacitiesMock" contiene esattamente 9 record

  @work-item:QA-20159
  Scenario: [DELAYER-POOL-MOCK-2] Verifica che i prodotti della colonna products vengano normalizzati con trim e deduplica
    Si carica una riga con products "AR, RS,AR" (spazi e prodotto ripetuto).
    Si verifica che vengano generati solo i record per AR e per RS, entrambi con products "AR,RS".

    When vengono caricate le capacità dei recapitisti mock tramite il file "MockCapacity_trim_dedup.csv"
    Then nella tabella "pn-PaperDeliveryDriverCapacitiesMock" esistono i seguenti record di capacità dichiarata:
      | pkSuffix              | products | capacity | peakCapacity |
      | ~poolIbridoP13~P13~AR | AR,RS    | 20       | 30           |
      | ~poolIbridoP13~P13~RS | AR,RS    | 20       | 30           |
    And la tabella "pn-PaperDeliveryDriverCapacitiesMock" contiene esattamente 2 record

  @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-MOCK-3] Verifica che un CSV di capacità mock non valido (<motivo>) venga rifiutato senza scritture parziali
    Si carica un file in cui la prima riga è valida e una riga successiva non lo è.
    Si verifica che INSERT_MOCK_CAPACITIES restituisca un errore e che la tabella resti vuota:
    la validazione avviene sull'intero file prima di qualsiasi scrittura.

    When il caricamento delle capacità dei recapitisti mock tramite il file "<file>" fallisce
    Then la tabella "pn-PaperDeliveryDriverCapacitiesMock" non contiene alcun record
    Examples:
      | file                                    | motivo                                      |
      | MockCapacity_products_vuoto.csv         | products vuoto sulla riga CAP               |
      | MockCapacity_prodotto_invalido.csv      | prodotto inesistente XX                     |
      | MockCapacity_duplicati_pool_diversi.csv | stessa chiave AR presente in pool diversi   |

  @work-item:QA-20159
  Scenario: [DELAYER-POOL-MOCK-4] Verifica che una chiave duplicata con lo stesso pool venga caricata una sola volta
    Si carica un file con la stessa riga AR,RS ripetuta due volte.
    Si verifica che il duplicato venga rimosso: in tabella ci sono solo i 2 record AR e RS.

    When vengono caricate le capacità dei recapitisti mock tramite il file "MockCapacity_duplicati_stesso_pool.csv"
    Then la tabella "pn-PaperDeliveryDriverCapacitiesMock" contiene esattamente 2 record

  @work-item:QA-20159
  Scenario: [DELAYER-POOL-MOCK-5] Verifica che con più di 25 record generati la scrittura in batch multipli sia completa
    Si carica un file di 10 righe con pool 890,AR,RS, che genera 30 record (oltre il limite di 25 item per BatchWriteItem).
    Si verifica che tutti i 30 record vengano scritti.

    When vengono caricate le capacità dei recapitisti mock tramite il file "MockCapacity_batch_30.csv"
    Then la tabella "pn-PaperDeliveryDriverCapacitiesMock" contiene esattamente 30 record

  @work-item:QA-20159
  Scenario: [DELAYER-POOL-MOCK-6] Verifica il flusso mock con pool ibridi e la pulizia DELETE_DATA delle capacità usate di tutti i pool
    Si caricano le capacità mock ibride di poolIbridoP13, si importano 13 spedizioni (8 890, 3 AR, 2 RS su CAP1_P13)
    e si esegue la BatchWorkflowStateMachine sulle tabelle mock.
    Si verifica la capacità usata per ciascun pool sul CAP, quindi che DELETE_DATA elimini le capacità usate con chiave
    driver~geoKey~products di tutti i pool, sia sulla provincia sia sul CAP: contatori residui falserebbero i test successivi.

    Given vengono caricate le capacità dei recapitisti mock tramite il file "MockCapacity_pool_ibrido.csv"
    And il CSV "tcPoolIbrido890.csv" è importato da S3 nella pn-DelayerPaperDeliveryMock tramite lambda di test con deliveryWeek "2026-04-27"
    And viene avviata la step function BatchWorkflowStateMachine sulle tabelle mock con deliveryDate "2026-04-27" e capacità di stampa giornaliera 10
    Then si verifica che la capacità utilizzata mock alla deliveryDate "2026-04-27" per pool di prodotti sia:
      | unifiedDeliveryDriverId | products | usedCapacity |
      | poolIbridoP13~CAP1_P13  | 890      | 5            |
      | poolIbridoP13~CAP1_P13  | AR,RS    | 5            |
    And devono esistere capacità utilizzate mock per la deliveryDate "2026-04-27", il recapitista "poolIbridoP13" e la geokey "P13"
    When viene richiesta la pulizia dei record delle tabelle mock tramite DELETE_DATA per il CSV "tcPoolIbrido890.csv"
    Then non devono esistere capacità utilizzate mock per la deliveryDate "2026-04-27", il recapitista "poolIbridoP13" e la geokey "P13"
    And non devono esistere capacità utilizzate mock per la deliveryDate "2026-04-27", il recapitista "poolIbridoP13" e la geokey "CAP1_P13"
