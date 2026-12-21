# Capacità di recapito per pool di prodotti (890 / AR / RS).
# Un pool è un gruppo di prodotti che condivide la stessa capacità di recapito, su provincia e su CAP:
# - Esclusiva: poolEsclusivoP12 su P12 (CAP1_P12, CAP2_P12) -> 890 | AR | RS
# - Ibrida:    poolIbridoP13 su P13 (CAP1_P13, CAP2_P13)    -> 890 | AR,RS
# - Parziale:  poolParzialeP14 su P14 (CAP1_P14)            -> 890,AR (RS non coperto)
# - Condivisa: infinityDriverP8 su P8 (CAP1_P8)              -> 890,AR,RS (AS-IS)
# Mittente "unknow" (salvo SL1): non ha limite mittente, le spedizioni passano dal job dei residui e si misura solo la capacità di recapito.
# Le capacità usate attese sono definite nel SRS: le spedizioni rimandate per saturazione non consumano capacità.
# Prerequisiti: righe Capacity della gara di test (P12, P13, P14 e products sui CAP di P8), versione v2 di P13 per le
# settimane 2027-03-01 e 2027-03-08, CSV tcPool*.csv caricati sul bucket della lambda di test.
# Scenari sequenziali (DelayerCapacityPoolTest): usano le stesse tabelle target e la stessa settimana di pianificazione.

Feature: Delayer — capacità di recapito per pool di prodotti

  @delayerPool @delayerPool1 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC1] Verifica che in configurazione ibrida le 890 oltre la capacità del pool dedicato non consumino la capacità del pool AR,RS
    Il recapitista poolIbridoP13 dichiara su P13 un pool 890 dedicato e un pool AR,RS condiviso (5 per CAP, 10 per provincia).
    Su CAP1_P13 arrivano 8 spedizioni 890, 3 AR e 2 RS: il pool 890 si satura e 3 spedizioni 890 vengono rimandate
    alla settimana successiva, mentre tutte le AR e le RS rientrano nel pool AR,RS.
    Si verifica la pianificazione e che GET_USED_CAPACITY restituisca un item per ciascun pool con la capacità usata attesa.
    Con un contatore unico (AS-IS) passerebbero 2 RS e 8 890 e le 3 AR verrebbero rimandate.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed             | quantita |
      | tcPoolIbrido890_ | 13       |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId       | comparative | limit |
      | unknow~RS~P13  | esattamente | 0     |
      | unknow~AR~P13  | esattamente | 0     |
      | unknow~890~P13 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | 890      | esattamente | 10    |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 10    |
      | poolIbridoP13~CAP1_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | AR,RS    | esattamente | 5     |
    And si verifica che la capacità disponibile settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | 890      | esattamente | 10    |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 10    |
      | poolIbridoP13~CAP1_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 5     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_SENDER_LIMIT"
    And vengono recuperate le notifiche al workflow step "EVALUATE_RESIDUAL_CAPACITY"
    And vengono recuperate le notifiche al workflow step "EVALUATE_DRIVER_CAPACITY"
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che il processo fino al workflow step "EVALUATE_PRINT_CAPACITY" abbia rispettato i criteri di ranking per almeno un test case:
      | categoria         | ordinamentoCampo   |
      | RS                | prepareRequestDate |
      | SECONDO_TENTATIVO | prepareRequestDate |
      | ALTRO             | notificationSentAt |
    Then verifica che le opportune notifiche siano state congelate e ricaricate con workflow step "EVALUATE_SENDER_LIMIT" e deliveryDate alla settimana seguente per almeno un test case
    And verifica che la spedizione con requestId "tcPoolIbrido890_5" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolIbrido890_6" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolIbrido890_8" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolIbrido890_11" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolIbrido890_13" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:
      | unifiedDeliveryDriverId | products | declaredCapacity | usedCapacity |
      | poolIbridoP13~P13       | 890      | 10               | 5            |
      | poolIbridoP13~P13       | AR,RS    | 10               | 5            |
      | poolIbridoP13~CAP1_P13  | 890      | 5                | 5            |
      | poolIbridoP13~CAP1_P13  | AR,RS    | 5                | 5            |
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13" e geoKey "P13" restituisce 2 pool
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13", geoKey "P13" e prodotto "890" restituisce il pool "890"
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                   | TOT |
      | "tcPoolIbrido890.csv" | 13  |

  @delayerPool @delayerPool2 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC2] Verifica che in configurazione ibrida AR e RS consumino lo stesso pool condiviso, con le RS pianificate prima delle AR
    Il recapitista poolIbridoP13 dichiara su CAP2_P13 un pool AR,RS da 5 e un pool 890 da 5.
    Arrivano 4 AR, 4 RS e 2 spedizioni 890: le 4 RS (priorità più alta) e la prima AR saturano il pool AR,RS,
    le altre 3 AR vengono rimandate mentre le 890 passano perché il loro pool è libero.
    Si verifica inoltre che GET_USED_CAPACITY filtrata per AR e per RS restituisca lo stesso item (un unico contatore per il pool).
    Un contatore per prodotto invece che per pool farebbe passare 4 AR + 4 RS su un pool da 5.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed              | quantita |
      | tcPoolIbridoARRS_ | 10       |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId       | comparative | limit |
      | unknow~RS~P13  | esattamente | 0     |
      | unknow~AR~P13  | esattamente | 0     |
      | unknow~890~P13 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | 890      | esattamente | 10    |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 10    |
      | poolIbridoP13~CAP1_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | AR,RS    | esattamente | 5     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che il processo fino al workflow step "EVALUATE_PRINT_CAPACITY" abbia rispettato i criteri di ranking per almeno un test case:
      | categoria         | ordinamentoCampo   |
      | RS                | prepareRequestDate |
      | SECONDO_TENTATIVO | prepareRequestDate |
      | ALTRO             | notificationSentAt |
    Then verifica che le opportune notifiche siano state congelate e ricaricate con workflow step "EVALUATE_SENDER_LIMIT" e deliveryDate alla settimana seguente per almeno un test case
    And verifica che la spedizione con requestId "tcPoolIbridoARRS_8" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolIbridoARRS_1" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolIbridoARRS_2" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolIbridoARRS_4" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolIbridoARRS_10" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:
      | unifiedDeliveryDriverId | products | declaredCapacity | usedCapacity |
      | poolIbridoP13~P13       | 890      | 10               | 2            |
      | poolIbridoP13~P13       | AR,RS    | 10               | 5            |
      | poolIbridoP13~CAP2_P13  | 890      | 5                | 2            |
      | poolIbridoP13~CAP2_P13  | AR,RS    | 5                | 5            |
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13" e geoKey "CAP2_P13" restituisce lo stesso item per i prodotti:
      | product |
      | AR      |
      | RS      |
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13", geoKey "CAP2_P13" e prodotto "RS" restituisce il pool "AR,RS"
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                    | TOT |
      | "tcPoolIbridoARRS.csv" | 10  |

  @delayerPool @delayerPool3 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC3] Verifica che in configurazione esclusiva la saturazione del pool AR non impatti i pool 890 e RS
    Il recapitista poolEsclusivoP12 dichiara su P12 un pool per ciascun prodotto (5 per CAP, 10 per provincia).
    Su CAP1_P12 arrivano 3 spedizioni 890, 7 AR e 5 RS: il pool AR si satura e 2 AR vengono rimandate,
    mentre le 890 e le RS vengono tutte pianificate nei rispettivi pool.
    Si verifica che GET_USED_CAPACITY restituisca 3 pool distinti sul CAP con la capacità usata attesa per ciascuno.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed             | quantita |
      | tcPoolEsclusivo_ | 15       |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId       | comparative | limit |
      | unknow~RS~P12  | esattamente | 0     |
      | unknow~AR~P12  | esattamente | 0     |
      | unknow~890~P12 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId   | products | comparative | limit |
      | poolEsclusivoP12~P12      | 890      | esattamente | 10    |
      | poolEsclusivoP12~P12      | AR       | esattamente | 10    |
      | poolEsclusivoP12~P12      | RS       | esattamente | 10    |
      | poolEsclusivoP12~CAP1_P12 | 890      | esattamente | 5     |
      | poolEsclusivoP12~CAP1_P12 | AR       | esattamente | 5     |
      | poolEsclusivoP12~CAP1_P12 | RS       | esattamente | 5     |
      | poolEsclusivoP12~CAP2_P12 | 890      | esattamente | 5     |
      | poolEsclusivoP12~CAP2_P12 | AR       | esattamente | 5     |
      | poolEsclusivoP12~CAP2_P12 | RS       | esattamente | 5     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    Then verifica che le opportune notifiche siano state congelate e ricaricate con workflow step "EVALUATE_SENDER_LIMIT" e deliveryDate alla settimana seguente per almeno un test case
    And verifica che la spedizione con requestId "tcPoolEsclusivo_3" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolEsclusivo_8" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolEsclusivo_9" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolEsclusivo_10" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolEsclusivo_15" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And GET_USED_CAPACITY per il recapitista "poolEsclusivoP12" e geoKey "CAP1_P12" restituisce 3 pool
    And si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:
      | unifiedDeliveryDriverId   | products | declaredCapacity | usedCapacity |
      | poolEsclusivoP12~CAP1_P12 | 890      | 5                | 3            |
      | poolEsclusivoP12~CAP1_P12 | AR       | 5                | 5            |
      | poolEsclusivoP12~CAP1_P12 | RS       | 5                | 5            |
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                   | TOT |
      | "tcPoolEsclusivo.csv" | 15  |

  @delayerPool @delayerPool4 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC4] Verifica che la saturazione di un CAP all'interno di un pool non impatti l'altro CAP e non consumi capacità provinciale
    Il recapitista poolEsclusivoP12 dichiara per il pool AR 5 spedizioni su CAP1_P12, 5 su CAP2_P12 e 10 sulla provincia.
    Arrivano 7 AR su CAP1_P12 e 4 AR su CAP2_P12: CAP1_P12 si satura e 2 AR vengono rimandate, tutte le AR di CAP2_P12 vengono pianificate.
    Si verifica che la provincia conti solo le spedizioni ammesse (5 + 4 = 9): se contasse anche le rimandate (11)
    risulterebbe piena senza esserlo.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed             | quantita |
      | tcPoolCapSaturo_ | 11       |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId      | comparative | limit |
      | unknow~AR~P12 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId   | products | comparative | limit |
      | poolEsclusivoP12~P12      | AR       | esattamente | 10    |
      | poolEsclusivoP12~CAP1_P12 | AR       | esattamente | 5     |
      | poolEsclusivoP12~CAP2_P12 | AR       | esattamente | 5     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    Then verifica che le opportune notifiche siano state congelate e ricaricate con workflow step "EVALUATE_SENDER_LIMIT" e deliveryDate alla settimana seguente per almeno un test case
    And verifica che la spedizione con requestId "tcPoolCapSaturo_5" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPoolCapSaturo_6" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolCapSaturo_7" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPoolCapSaturo_11" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:
      | unifiedDeliveryDriverId   | products | declaredCapacity | usedCapacity |
      | poolEsclusivoP12~P12      | AR       | 10               | 9            |
      | poolEsclusivoP12~CAP1_P12 | AR       | 5                | 5            |
      | poolEsclusivoP12~CAP2_P12 | AR       | 5                | 4            |
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                   | TOT |
      | "tcPoolCapSaturo.csv" | 11  |

  @delayerPool @delayerPool5 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC5] Verifica che con tutti i pool saturi tutte le spedizioni vengano rimandate alla settimana successiva
    Nella settimana 2027-03-01 la versione v2 della gara porta a 0 tutti i pool di poolIbridoP13 su P13 (provincia e CAP).
    Arrivano 2 spedizioni 890, 2 AR e 2 RS su CAP1_P13: nessuna deve arrivare in EVALUATE_PRINT_CAPACITY né in SENT_TO_PREPARE_PHASE_2,
    tutte devono essere rimandate alla settimana successiva.
    Una paginazione errata elaborerebbe spedizioni senza capacità o le lascerebbe "appese" invece di rimandarle.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed             | quantita | deliveryWeek |
      | tcPoolTuttiZero_ | 6        | 2027-03-01   |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId       | comparative | limit |
      | unknow~RS~P13  | esattamente | 0     |
      | unknow~AR~P13  | esattamente | 0     |
      | unknow~890~P13 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | 890      | esattamente | 0     |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 0     |
      | poolIbridoP13~CAP1_P13  | 890      | esattamente | 0     |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 0     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine con deliveryDate: "2027-03-01"
    And verifica che non esistano notifiche al workflow step "EVALUATE_PRINT_CAPACITY" per il seed "tcPoolTuttiZero_"
    Then verifica che le opportune notifiche siano state congelate e ricaricate con workflow step "EVALUATE_SENDER_LIMIT" e deliveryDate alla settimana seguente per almeno un test case
    And vengono simulate internamente le operazioni di DelayerToPaperChannelStateMachine
    And vengono avviate le 1 esecuzioni della step function DelayerToPaperChannelStateMachine
    And verifica che non esistano notifiche al workflow step "SENT_TO_PREPARE_PHASE_2" per il seed "tcPoolTuttiZero_"
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                   | TOT |
      | "tcPoolTuttiZero.csv" | 6   |

  @delayerPool @delayerPool6 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC6] Verifica che una variazione temporanea (v2) del solo pool 890 non modifichi la capacità del pool AR,RS
    Nella settimana 2027-03-08 la versione v2 della gara porta a 0 solo il pool 890 di poolIbridoP13 su P13 (fermo delle sole 890),
    mentre il pool AR,RS resta quello della v1 (5 per CAP).
    Arrivano 2 spedizioni 890 e 3 AR su CAP1_P13: le 890 vengono rimandate, le AR vengono pianificate.
    Se la versione più recente fosse scelta per recapitista invece che per pool, la riga v2 delle 890 farebbe scartare la riga AR,RS della v1.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed           | quantita | deliveryWeek |
      | tcPool890Zero_ | 5        | 2027-03-08   |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId       | comparative | limit |
      | unknow~AR~P13  | esattamente | 0     |
      | unknow~890~P13 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | 890      | esattamente | 0     |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 10    |
      | poolIbridoP13~CAP1_P13  | 890      | esattamente | 0     |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | 890      | esattamente | 0     |
      | poolIbridoP13~CAP2_P13  | AR,RS    | esattamente | 5     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine con deliveryDate: "2027-03-08"
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    Then verifica che le opportune notifiche siano state congelate e ricaricate con workflow step "EVALUATE_SENDER_LIMIT" e deliveryDate alla settimana seguente per almeno un test case
    And verifica che la spedizione con requestId "tcPool890Zero_1" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPool890Zero_2" sia al workflow step "EVALUATE_SENDER_LIMIT"
    And verifica che la spedizione con requestId "tcPool890Zero_3" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And verifica che la spedizione con requestId "tcPool890Zero_5" sia al workflow step "EVALUATE_PRINT_CAPACITY"
    And si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:
      | unifiedDeliveryDriverId | products | declaredCapacity | usedCapacity |
      | poolIbridoP13~CAP1_P13  | AR,RS    | 5                | 3            |
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                 | TOT |
      | "tcPool890Zero.csv" | 5   |

  @delayerPool @delayerPool7 @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC7] Verifica che GET_USED_CAPACITY restituisca solo i pool che hanno consumato capacità
    Il recapitista poolIbridoP13 riceve in settimana solo 3 AR su CAP1_P13: il pool AR,RS consuma capacità, il pool 890 no.
    Si verifica che GET_USED_CAPACITY restituisca un solo pool (AR,RS) sia sul CAP sia sulla provincia e che, filtrando per 890,
    risponda con una lista vuota invece che con item vuoti o fittizi.
    Senza record di capacità usata il job dei residui deve usare il fallback "usato = 0", non una capacità nulla.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed          | quantita |
      | tcPoolSoloAR_ | 3        |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId      | comparative | limit |
      | unknow~AR~P13 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 10    |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | AR,RS    | esattamente | 5     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    Then GET_USED_CAPACITY per il recapitista "poolIbridoP13" e geoKey "CAP1_P13" restituisce 1 pool
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13", geoKey "CAP1_P13" e prodotto "AR" restituisce il pool "AR,RS"
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13", geoKey "CAP1_P13" e prodotto "890" non restituisce alcun pool
    And GET_USED_CAPACITY per il recapitista "poolIbridoP13" e geoKey "P13" restituisce 1 pool
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                | TOT |
      | "tcPoolSoloAR.csv" | 3   |

  @delayerPool @delayerPool8 @regression @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC8] Verifica che la modalità condivisa (AS-IS) su una provincia esistente gestisca un unico pool 890,AR,RS
    Il recapitista infinityDriverP8 dichiara su P8 un'unica capacità condivisa da 890, AR e RS (come prima della feature).
    Arrivano 2 spedizioni per ciascun prodotto su CAP1_P8: devono essere tutte pianificate.
    Senza colonna products gli step mantengono il comportamento AS-IS; GET_USED_CAPACITY deve restituire un unico pool
    e lo stesso item filtrando per 890, AR o RS.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed             | quantita |
      | tcPoolCondiviso_ | 6        |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId      | comparative | limit |
      | unknow~RS~P8  | esattamente | 0     |
      | unknow~AR~P8  | esattamente | 0     |
      | unknow~890~P8 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId  | comparative | limit |
      | infinityDriverP8~P8      | almeno      | 6     |
      | infinityDriverP8~CAP1_P8 | almeno      | 6     |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    Then GET_USED_CAPACITY per il recapitista "infinityDriverP8" e geoKey "CAP1_P8" restituisce 1 pool
    And GET_USED_CAPACITY per il recapitista "infinityDriverP8" e geoKey "CAP1_P8" restituisce lo stesso item per i prodotti:
      | product |
      | 890     |
      | AR      |
      | RS      |
    And si verifica che la capacità utilizzata dei recapitisti per pool di prodotti sia:
      | unifiedDeliveryDriverId  | products  | declaredCapacity | usedCapacity |
      | infinityDriverP8~CAP1_P8 | 890,AR,RS | 35000            | 6            |
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                   | TOT |
      | "tcPoolCondiviso.csv" | 6   |

  # Atteso da confermare: comportamento non definito nel SRS. Ipotesi: RS su P14 trattata come "non censita", come in DELAYER-TC5
  @delayerPool @delayerPool9 @da_confermare @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-TC9] Verifica la gestione di una spedizione con prodotto non coperto da alcun pool del recapitista
    Il recapitista poolParzialeP14 dichiara su P14 un solo pool 890,AR e riceve 2 RS su CAP1_P14.
    Il comportamento non è definito nel SRS: l'ipotesi è che le RS vengano trattate come su provincia non censita,
    senza essere pianificate in EVALUATE_PRINT_CAPACITY e senza generare capacità usata per RS.

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed                      | quantita |
      | tcPoolProdottoNonCoperto_ | 2        |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId      | comparative | limit |
      | unknow~RS~P14 | esattamente | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId  | products | comparative | limit |
      | poolParzialeP14~P14      | 890,AR   | esattamente | 10    |
      | poolParzialeP14~CAP1_P14 | 890,AR   | esattamente | 10    |
    And viene impostato il limite massimo di 180000 spedizioni in SENT_TO_PREPARE_PHASE_2 per ogni esecuzione di DelayerToPaperChannelStateMachine
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    Then verifica che non esistano notifiche al workflow step "EVALUATE_PRINT_CAPACITY" per il seed "tcPoolProdottoNonCoperto_"
    And GET_USED_CAPACITY per il recapitista "poolParzialeP14", geoKey "CAP1_P14" e prodotto "RS" non restituisce alcun pool
    And verifica la corretta pianificazione di ogni test case
    Examples:
      | csv                            | TOT |
      | "tcPoolProdottoNonCoperto.csv" | 2   |

  # Prerequisito: stime censite per il mittente poolSenderP13 su P13 (890 e AR), come per ranking2nd_890 su P1
  @delayerPool @delayerPoolSL @prerequisiti_dati @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-SL1] Verifica che il limite mittente sia calcolato sulla capacità del gruppo di prodotti nella configurazione ibrida
    L'ente poolSenderP13, con stime censite su P13, invia 6 spedizioni 890 e 6 AR verso poolIbridoP13 (pool 890 e AR,RS).
    Si verifica che la quota garantita sia calcolata sulla capacità del gruppo di prodotti che contiene il prodotto,
    contando il pool condiviso AR,RS una sola volta (su DB ha un record per AR e uno per RS) e sottraendo gli EXCLUDE
    dei soli prodotti del gruppo (gli EXCLUDE delle 890 non riducono la quota di AR).

    Given vengono puliti i dati dalle tabelle target
    Given il CSV <csv> contiene <TOT> notifiche distribuite tra i seguenti test case:
      | seed               | quantita |
      | tcPoolSenderLimit_ | 12       |
    And si presuppone che il limite mittente settimanale (paId-product_type-province) sia:
      | senderId              | comparative | limit |
      | poolSenderP13~890~P13 | almeno      | 0     |
      | poolSenderP13~AR~P13  | almeno      | 0     |
    And si presume che il limite settimanale dei recapitisti (unifiedDeliveryDriver-geoKey) sia:
      | unifiedDeliveryDriverId | products | comparative | limit |
      | poolIbridoP13~P13       | 890      | esattamente | 10    |
      | poolIbridoP13~P13       | AR,RS    | esattamente | 10    |
      | poolIbridoP13~CAP1_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP1_P13  | AR,RS    | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | 890      | esattamente | 5     |
      | poolIbridoP13~CAP2_P13  | AR,RS    | esattamente | 5     |
    And il CSV <csv> è importato da S3 nella pn-DelayerPaperDelivery tramite lambda di test
    And vengono simulate internamente le operazioni di BatchWorkflowStateMachine
    When viene avviata la step function BatchWorkflowStateMachine
    And vengono recuperate le notifiche al workflow step "EVALUATE_PRINT_CAPACITY"
    Then verifica la corretta pianificazione di ogni test case
    And viene verificato che il limite garantito per la pa: "poolSenderP13" relativo a provincia: "P13", prodotto: "AR" sia corretto
    And viene verificato che il limite garantito per la pa: "poolSenderP13" relativo a provincia: "P13", prodotto: "890" sia corretto
    Examples:
      | csv                     | TOT |
      | "tcPoolSenderLimit.csv" | 12  |
