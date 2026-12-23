# GET_DECLARED_CAPACITY sulle capacità di gara per pool di prodotti: nessuna Step Function, test rapidi in sola lettura.
# Prerequisito: righe Capacity della gara di test per P12 (esclusiva), P13 (ibrida, con v2 sulle settimane 2027-03-01 e 2027-03-08)
# e products valorizzato sulle righe CAP delle province esistenti (P8 condivisa).
# 2027-02-01 è una settimana qualsiasi di validità della gara v1, fuori dalle settimane modificate dalla v2.

Feature: Delayer — capacità dichiarate per pool di prodotti (senza Step Function)

  @delayerPoolNoSF @work-item:QA-20159
  Scenario: [DELAYER-POOL-DECL-1] Verifica che in configurazione ibrida GET_DECLARED_CAPACITY restituisca un item per pool senza duplicare il pool condiviso
    Il recapitista poolIbridoP13 dichiara su P13 un pool 890 e un pool AR,RS: su DynamoDB la riga AR,RS genera due record (uno per AR e uno per RS).
    Si verifica che GET_DECLARED_CAPACITY restituisca esattamente due item, uno per pool, senza duplicare AR,RS per ciascun prodotto.

    Then GET_DECLARED_CAPACITY per la provincia "P13" alla deliveryDate "2027-02-01" restituisce:
      | unifiedDeliveryDriver | products | capacity |
      | poolIbridoP13         | 890      | 10       |
      | poolIbridoP13         | AR,RS    | 10       |

  @delayerPoolNoSF @work-item:QA-20159
  Scenario: [DELAYER-POOL-DECL-2] Verifica che in configurazione esclusiva GET_DECLARED_CAPACITY restituisca un item per ciascun prodotto
    Il recapitista poolEsclusivoP12 dichiara su P12 un pool distinto per 890, AR e RS.
    Si verifica che GET_DECLARED_CAPACITY restituisca tre item, ciascuno con la propria capacità.

    Then GET_DECLARED_CAPACITY per la provincia "P12" alla deliveryDate "2027-02-01" restituisce:
      | unifiedDeliveryDriver | products | capacity |
      | poolEsclusivoP12      | 890      | 10       |
      | poolEsclusivoP12      | AR       | 10       |
      | poolEsclusivoP12      | RS       | 10       |

  @delayerPoolNoSF @work-item:QA-20159
  Scenario Outline: [DELAYER-POOL-DECL-3] Verifica che il filtro product di GET_DECLARED_CAPACITY restituisca il pool che contiene il prodotto
    Si invoca GET_DECLARED_CAPACITY su P13 con il parametro opzionale product.
    Si verifica che venga restituito il solo pool che contiene il prodotto richiesto: 890 per le 890, AR,RS sia per AR sia per RS.

    Then GET_DECLARED_CAPACITY per la provincia "P13", la deliveryDate "2027-02-01" e il prodotto "<product>" restituisce:
      | unifiedDeliveryDriver | products   | capacity   |
      | poolIbridoP13         | <products> | <capacity> |
    Examples:
      | product | products | capacity |
      | 890     | 890      | 10       |
      | AR      | AR,RS    | 10       |
      | RS      | AR,RS    | 10       |

  @delayerPoolNoSF @work-item:QA-20159
  Scenario: [DELAYER-POOL-DECL-4] Verifica che la pk restituita da GET_DECLARED_CAPACITY sia normalizzata senza il segmento prodotto
    Su DynamoDB la pk delle capacità dichiarate è tenderId~driver~geoKey~product, con un record per prodotto.
    Si verifica che GET_DECLARED_CAPACITY restituisca per ogni pool una pk normalizzata che non termina con il segmento prodotto.

    Then le pk restituite da GET_DECLARED_CAPACITY per la provincia "P13" alla deliveryDate "2027-02-01" non contengono il segmento prodotto

  @delayerPoolNoSF @work-item:QA-20159
  Scenario: [DELAYER-POOL-DECL-5] Verifica che con la versione v2 della gara venga restituita la versione più recente del solo pool modificato
    Nella settimana 2027-03-08 la v2 della gara porta a 0 solo il pool 890 di poolIbridoP13 su P13.
    Si verifica che GET_DECLARED_CAPACITY restituisca la v2 per il pool 890 e la v1 per il pool AR,RS:
    la versione più recente va scelta per pool, non per recapitista.

    Then GET_DECLARED_CAPACITY per la provincia "P13" alla deliveryDate "2027-03-08" restituisce:
      | unifiedDeliveryDriver | products | capacity |
      | poolIbridoP13         | 890      | 0        |
      | poolIbridoP13         | AR,RS    | 10       |

  @delayerPoolNoSF @regression @work-item:QA-20159
  Scenario: [DELAYER-POOL-DECL-6] Verifica che in modalità condivisa (AS-IS) GET_DECLARED_CAPACITY restituisca un unico item 890,AR,RS
    Il recapitista infinityDriverP8 dichiara su P8 un'unica capacità condivisa da 890, AR e RS.
    Si verifica che GET_DECLARED_CAPACITY restituisca un solo item con il pool 890,AR,RS e la capacità dichiarata.

    Then GET_DECLARED_CAPACITY per la provincia "P8" alla deliveryDate "2027-02-01" restituisce:
      | unifiedDeliveryDriver | products  | capacity |
      | infinityDriverP8      | 890,AR,RS | 35000    |
