# Layer semantico Interop 0.2.0

Dominio Interop esposto da Portale BFF, gateway M2M v3 e precedente, Authorization Server e feed eventi. Per release diverse dalla baseline verificare il contratto applicabile. Developer Portal e servizi esterni (per esempio probing e tracing) restano da integrare.

Baseline `develop` · `76d274926ee6f0a5d33a41e6b888919d3b189e50`

Cita l’ID e verifica il canale, l’operazione e la versione del contratto. Una regola documentata può sostenere un rilievo solo entro il suo ambito. Una regola in bozza o una questione aperta può sostenere una domanda da chiarire. La confidenza documentale e la validazione umana sono indipendenti.

## Fonti

- [BFF](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/bffApi.yml)
- [M2M v3](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/m2mGatewayApiV3.yml)
- [M2M precedente](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/m2mGatewayApi.yml)
- [Authorization Server](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/authorizationServerApi.yml)
- [Eventi M2M](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/m2mEventApi.yml)

## Copertura dei contratti

Le operazioni censite sono raggruppate per primo tag OpenAPI. Le citazioni dirette contano le operazioni richiamate da almeno un criterio o quesito.

| Fonte | Operazioni censite | Operazioni citate direttamente |
| --- | ---: | ---: |
| BFF | 275 | 20 |
| M2M v3 | 252 | 21 |
| M2M precedente | 195 | 1 |
| Authorization Server | 3 | 2 |
| Eventi M2M | 14 | 13 |

## Concetti, attori e relazioni

- **E-service** — Risorsa che identifica il servizio. Il percorso API della versione contiene sia l'identificativo dell'e-service sia descriptorId.
- **Versione (descriptor)** — Risorsa identificata da descriptorId nel contesto dell'e-service. Le operazioni del pilota agiscono sulla singola versione.
- **Erogatore e fruitore** — Ruoli distinti rispetto all'e-service. Le autorizzazioni per le singole transizioni restano da verificare.
- **Delegante e delegato** — Attori del flusso di delega. Il BFF espone approvazione e rifiuto di una nuova versione delegata. La matrice dei permessi è da verificare.
- **Accordo** — Collega la fruizione di un e-service al fruitore e alla versione interessata. Lo stato dell’accordo è distinto dallo stato della versione.
- **Finalità e versione della finalità** — La finalità è collegabile a un client. La versione della finalità ha un proprio stato, distinto da quello dell’analisi del rischio.
- **Template di e-service e template di finalità** — Risorse di configurazione con operazioni e stati propri. Le transizioni del template non si trasferiscono automaticamente all’istanza.
- **Client, chiave e portachiavi erogatore** — Il client può essere collegato a una finalità. Client e portachiavi erogatore espongono operazioni distinte sulle rispettive chiavi.
- **Aderente e attributi** — Gli attributi sono associati all’aderente o configurati come requisiti delle versioni. Il contratto distingue certificati, certificati discreti, dichiarati e verificati.
- **Eventi e notifiche** — I feed M2M espongono eventi per tipo di risorsa. Il BFF espone notifiche in-app e preferenze di notifica.
- **Voucher** — L’Authorization Server espone operazioni distinte per l’emissione ordinaria e per gli scambi asincroni.

## Stati esposti della versione di un e-service

`DRAFT`, `PUBLISHED`, `DEPRECATED`, `SUSPENDED`, `ARCHIVED`, `WAITING_FOR_APPROVAL`, `ARCHIVING`, `ARCHIVING_SUSPENDED`.

## Criteri documentati per la review dei PST

### INTEROP-ESV-001 · Vincolo OpenAPI

Entrambi i canali espongono l'enum di stati riportato sopra.

Se il PST asserisce il valore tecnico del campo di stato basato su questo schema, confrontarlo con l'enum del canale.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/EServiceDescriptorState/enum`
- Fonte M2M v3 · `#/components/schemas/EServiceDescriptorState/enum`

### INTEROP-ESV-002 · Vincolo OpenAPI

Il successo di publishDescriptor è HTTP 204 nel BFF e HTTP 200 con EServiceDescriptor in M2M v3.

Per uno scenario HTTP controllare status e struttura della risposta nel canale dichiarato. Se il PST BFF verifica anche lo stato risultante, individuarne l'osservabile.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1eservices~1{eServiceId}~1descriptors~1{descriptorId}~1publish/post/responses/204`
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1publish/post/responses/200`

### INTEROP-ESV-003 · Comportamento descritto in OpenAPI

La descrizione della pubblicazione M2M v3 indica DRAFT come stato di partenza.

Per il caso nominale M2M v3 verificare che lo stato iniziale della versione sia DRAFT.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1publish/post/description`

### INTEROP-ESV-004 · Comportamento descritto in OpenAPI

La sospensione porta PUBLISHED o DEPRECATED a SUSPENDED e ARCHIVING a ARCHIVING_SUSPENDED.

- `PUBLISHED` → `SUSPENDED`
- `DEPRECATED` → `SUSPENDED`
- `ARCHIVING` → `ARCHIVING_SUSPENDED`

Controllare che il PST espliciti lo stato di partenza quando cambia l'esito. Una sospensione da ARCHIVING deve verificare ARCHIVING_SUSPENDED.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1eservices~1{eServiceId}~1descriptors~1{descriptorId}~1suspend/post/description`
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1suspend/post/description`

### INTEROP-ESV-005 · Comportamento descritto in OpenAPI

La pianificazione M2M v3 dell'archiviazione porta DEPRECATED ad ARCHIVING e SUSPENDED ad ARCHIVING_SUSPENDED.

- `DEPRECATED` → `ARCHIVING`
- `SUSPENDED` → `ARCHIVING_SUSPENDED`

Verificare lo stato prima e dopo la pianificazione. L'effetto alla scadenza del periodo di grazia è trattato in INTEROP-ESV-Q04.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1scheduleArchive/post/description`

### INTEROP-ESV-006 · Vincolo OpenAPI

GracePeriodDays ammette 30, 60, 90 e 120 giorni in entrambi i canali. M2M v3 dichiara default 60 per la pianificazione.

Per un valore esplicito controllare l'enum. Per un'omissione in M2M v3 verificare l'attesa di 60 giorni. Per il BFF chiedere evidenza dell'eventuale valore atteso in caso di omissione.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/GracePeriodDays/enum`
- Fonte M2M v3 · `#/components/schemas/GracePeriodDays`
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1scheduleArchive/post/description`

### INTEROP-ESV-007 · Comportamento descritto in OpenAPI

In M2M v3 l'annullamento dell'archiviazione parte da ARCHIVING o ARCHIVING_SUSPENDED e riporta il descriptor a DEPRECATED o SUSPENDED.

Controllare che il PST espliciti lo stato di partenza e motivi l'esito specifico previsto per il caso. Consultare INTEROP-ESV-Q05 per la corrispondenza tra i singoli stati.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1scheduleArchive/delete/description`

### INTEROP-ESV-008 · Comportamento descritto in OpenAPI

Il gateway M2M precedente documenta che la creazione di un descriptor richiede che l’e-service non ne abbia già uno in DRAFT.

Distinguere la creazione nominale da quella con una bozza già presente.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M precedente · `#/paths/~1eservices~1{eserviceId}~1descriptors/post/description`

### INTEROP-CAT-001 · Comportamento descritto in OpenAPI

Il catalogo BFF featured restituisce al massimo 12 elementi, ordinati dal più recente, con gli attributi certificati richiesti e senza accordo attivo o sospeso del richiedente.

Per il feed featured verificare ordine, limite e criteri di eleggibilità con dati iniziali espliciti.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1catalog~1featured/get/description`

### INTEROP-AGR-001 · Comportamento descritto in OpenAPI

In M2M v3 l’invio di un accordo DRAFT può produrre ACTIVE se i requisiti sono soddisfatti, oppure PENDING altrimenti.

Esplicitare quali requisiti sono verificati nello scenario prima di scegliere ACTIVE o PENDING.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1agreements~1{agreementId}~1submit/post/description`

### INTEROP-AGR-002 · Comportamento descritto in OpenAPI

Il BFF documenta che approvazione e riattivazione possono lasciare l’accordo sospeso se un’altra parte lo ha sospeso.

Esplicitare chi ha applicato la sospensione prima di asserire la riattivazione.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1agreements~1{agreementId}~1approve/post/responses/200/description`
- Fonte BFF · `#/paths/~1agreements~1{agreementId}~1unsuspend/post/responses/200/description`

### INTEROP-PUR-001 · Comportamento descritto in OpenAPI

In M2M v3 la sospensione della finalità parte da ACTIVE o SUSPENDED e produce SUSPENDED. La descrizione contempla sospensioni precedenti del fruitore o dell’erogatore.

Indicare chi agisce e chi ha già sospeso la finalità quando il caso dipende dalla sospensione preesistente.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1purposes~1{purposeId}~1suspend/post/description`

### INTEROP-PUR-002 · Vincolo OpenAPI

Il BFF espone enum distinti per la versione della finalità e per la firma dell’analisi del rischio.

Confrontare lo stato atteso del PST con lo schema della risorsa effettivamente osservata.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/PurposeVersionState/enum`
- Fonte BFF · `#/components/schemas/RiskAnalysisSigningState/enum`

### INTEROP-RIS-001 · Comportamento descritto in OpenAPI

Il BFF documenta il rifiuto dell’analisi del rischio da parte del reviewer per la sola modalità AdminWritesReviewerSigns.

Per un rifiuto da parte del reviewer, esplicitare la modalità configurata.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1purposes~1{purposeId}~1riskAnalysis~1reject/post/description`
- Fonte BFF · `#/components/schemas/RiskAnalysisReviewMode/enum`

### INTEROP-TPL-001 · Comportamento descritto in OpenAPI

La pubblicazione M2M v3 della versione del template di e-service porta DRAFT a PUBLISHED.

Verificare che il PST osservi la versione del template e specifichi lo stato iniziale.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eserviceTemplates~1{templateId}~1versions~1{versionId}~1publish/post/description`

### INTEROP-TPL-002 · Comportamento descritto in OpenAPI

In M2M v3 un template di finalità passa da DRAFT a PUBLISHED con publish e da PUBLISHED a SUSPENDED con suspend.

Specificare lo stato iniziale corrispondente all’operazione e osservare lo stato del template.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1purposeTemplates~1{purposeTemplateId}~1publish/post/description`
- Fonte M2M v3 · `#/paths/~1purposeTemplates~1{purposeTemplateId}~1suspend/post/description`

### INTEROP-DEL-001 · Comportamento descritto in OpenAPI

La creazione M2M v3 di una delega di fruizione o erogazione è documentata in WAITING_FOR_APPROVAL.

Distinguere creazione e approvazione. Nel caso nominale di creazione verificare attesa di approvazione.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1consumerDelegations/post/description`
- Fonte M2M v3 · `#/paths/~1producerDelegations/post/description`

### INTEROP-DEL-002 · Vincolo OpenAPI

Nel BFF le operazioni di rifiuto delle deleghe usano un payload con motivazione obbligatoria di almeno un carattere.

Per il rifiuto verificare che lo scenario specifichi la motivazione e distingua il caso nominale dal campo assente o vuoto.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1consumers~1delegations~1{delegationId}~1reject/post/requestBody`
- Fonte BFF · `#/paths/~1producers~1delegations~1{delegationId}~1reject/post/requestBody`
- Fonte BFF · `#/components/schemas/RejectDelegationPayload`

### INTEROP-CLI-001 · Comportamento descritto in OpenAPI

In M2M v3 il collegamento di una finalità a un client richiede che la finalità sia attiva o sospesa.

Esplicitare lo stato della finalità. Un caso nominale con finalità sospesa è compatibile con la descrizione.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1clients~1{clientId}~1purposes/post/description`

### INTEROP-CLI-002 · Vincolo OpenAPI

Il BFF espone i tipi di client API e CONSUMER.

Se il PST asserisce il valore tecnico del tipo, confrontarlo con lo schema del client.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/ClientKind/enum`

### INTEROP-KEY-001 · Comportamento descritto in OpenAPI

Le operazioni M2M v3 di cancellazione chiave del client e chiave del portachiavi erogatore mirano alla chiave identificata nella risorsa padre indicata.

Per distinguere le due operazioni, indicare il client o il portachiavi e osservare la chiave nella risorsa corretta.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1clients~1{clientId}~1keys~1{keyId}/delete/description`
- Fonte M2M v3 · `#/paths/~1producerKeychains~1{keychainId}~1keys~1{keyId}/delete/description`

### INTEROP-ATT-001 · Vincolo OpenAPI

Il BFF distingue CERTIFIED, DECLARED, VERIFIED e CERTIFIED_DISCRETE.

Controllare il valore tecnico del tipo di attributo e la risorsa su cui è osservato.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/AttributeKind/enum`

### INTEROP-ATT-002 · Comportamento descritto in OpenAPI

M2M v3 espone assegnazioni all’aderente distinte per i quattro tipi di attributo.

Per la verifica dell’assegnazione esplicitare tipo e tenant, oltre all’identità dell’attributo.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1tenants~1{tenantId}~1certifiedAttributes/post/description`
- Fonte M2M v3 · `#/paths/~1tenants~1{tenantId}~1certifiedDiscreteAttributes/post/description`
- Fonte M2M v3 · `#/paths/~1tenants~1{tenantId}~1declaredAttributes/post/description`
- Fonte M2M v3 · `#/paths/~1tenants~1{tenantId}~1verifiedAttributes/post/description`

### INTEROP-AUTH-001 · Vincolo OpenAPI

L’Authorization Server espone due operazioni di emissione separate, ordinaria e asincrona. Entrambe dichiarano una richiesta application/x-www-form-urlencoded.

Indicare quale flusso è sotto test e confrontare percorso e media type con il contratto pertinente.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte Authorization Server · `#/paths/~1token.oauth2/post/requestBody`
- Fonte Authorization Server · `#/paths/~1token.oauth2.async/post/requestBody`

### INTEROP-AUTH-002 · Comportamento descritto in OpenAPI

Il BFF espone una diagnostica della generazione del token che include la validazione opzionale della prova DPoP.

Identificare l’osservabile diagnostico quando il PST riguarda i passaggi di validazione e distinguere la diagnostica dall’emissione.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1tools~1validateTokenGeneration/post/description`
- Fonte BFF · `#/components/schemas/TokenGenerationValidationSteps`

### INTEROP-EVT-001 · Comportamento descritto in OpenAPI

Nei feed del contratto Eventi M2M gli eventi sono successivi all’ID richiesto e ordinati dal più vecchio al più recente.

Indicare feed e cursore e verificare esclusione dell’evento del cursore e ordine dei risultati.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte Eventi M2M · `#/paths/~1events~1eservices/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1agreements/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1purposes/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1tenants/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1attributes/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1consumerDelegations/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1producerDelegations/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1clients/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1producerKeychains/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1keys/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1producerKeys/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1eserviceTemplates/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1purposeTemplates/get/description`

### INTEROP-NOT-001 · Vincolo OpenAPI

Nel BFF markNotificationsAsRead risponde 200 in caso di successo. markNotificationAsRead e markNotificationsAsUnread rispondono 204.

Se il PST verifica la risposta HTTP distinguere operazione singola, massiva e azione di lettura o ripristino.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1inAppNotifications~1bulk~1markAsRead/post/responses/200`
- Fonte BFF · `#/paths/~1inAppNotifications~1{notificationId}~1markAsRead/post/responses/204`
- Fonte BFF · `#/paths/~1inAppNotifications~1bulk~1markAsUnread/post/responses/204`

### INTEROP-PRI-001 · Vincolo OpenAPI

Il BFF distingue il recupero del consenso dell’utente dall’accettazione dell’informativa. Il recupero dichiara 200 e l’accettazione 204.

Per il PST usare la risposta dell’operazione pertinente e osservare separatamente il consenso salvato se è parte del requisito.

- Uso in review · rilievo se il caso contraddice il contratto applicabile
- Confidenza documentale · alta. Evidenza esplicita nella baseline, entro il canale e il punto di contratto citati.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1user~1consent~1{consentType}/get/responses/200`
- Fonte BFF · `#/paths/~1user~1consent~1{consentType}/post/responses/204`

## Regole in bozza

### INTEROP-CAT-002 · Inferenza da validare

La visibilità di un descriptor in archiviazione potrebbe dipendere dalla vista del catalogo e dall’aderente.

Chiedere quale vista e quale rapporto con l’e-service determinano la visibilità attesa.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1catalog/get/description`
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1scheduleArchive/post/description`

### INTEROP-AGR-003 · Inferenza da validare

L’esito PENDING potrebbe dipendere dalla policy di approvazione e dagli attributi richiesti in combinazioni differenti.

Chiedere la matrice dei requisiti e l’ordine di valutazione prima di associare una singola condizione a PENDING.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1agreements~1{agreementId}~1submit/post/description`
- Fonte BFF · `#/components/schemas/AgreementState/enum`

### INTEROP-RIS-002 · Inferenza da validare

La firma dell’analisi potrebbe essere una precondizione della pubblicazione solo per configurazioni specifiche.

Chiedere modalità, firmatario e stato osservabile richiesti dalla pubblicazione.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1purposes~1{purposeId}~1riskAnalysis~1sign/post/description`
- Fonte BFF · `#/components/schemas/RiskAnalysisReviewMode/enum`

### INTEROP-TPL-003 · Inferenza da validare

La pubblicazione di una nuova versione del template di e-service potrebbe avere effetti differenti sulle istanze esistenti.

Chiedere se l’aggiornamento sia automatico, esplicito o condizionato e quale evidenza lo dimostri.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eserviceTemplates~1{templateId}~1versions~1{versionId}~1publish/post/description`

### INTEROP-DEL-003 · Inferenza da validare

La revoca di una delega potrebbe incidere sulle risorse collegate in modo diverso per erogazione e fruizione.

Chiedere quali risorse restano accessibili, a chi e dopo quale evento osservabile.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1producers~1delegations~1{delegationId}/delete/description`
- Fonte BFF · `#/paths/~1consumers~1delegations~1{delegationId}/delete/description`

### INTEROP-KEY-002 · Inferenza da validare

La rimozione di una chiave potrebbe avere un effetto differito sui controlli di emissione del voucher.

Chiedere quale controllo osservare, con quale finestra temporale e se i voucher già emessi sono interessati.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1clients~1{clientId}~1keys~1{keyId}/delete/description`
- Fonte Authorization Server · `#/paths/~1token.oauth2/post/description`

### INTEROP-ATT-003 · Inferenza da validare

La combinazione dei gruppi di attributi del descriptor potrebbe determinare il risultato dell’eleggibilità secondo regole proprie.

Chiedere come valutare attributi dentro e tra gruppi e come trattare le soglie discrete.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1certifiedAttributes~1groups~1{groupIndex}~1attributes/post/description`
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1certifiedDiscreteAttributes~1groups~1{groupIndex}~1attributes/post/description`

### INTEROP-AUTH-003 · Inferenza da validare

L’emissione del voucher potrebbe dipendere da più stati di piattaforma valutati con priorità diverse.

Chiedere la matrice client, finalità, accordo e versione per l’errore atteso nel caso specifico.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/TokenGenerationValidationSteps`
- Fonte Authorization Server · `#/paths/~1token.oauth2/post/responses`

### INTEROP-EVT-002 · Inferenza da validare

La correlazione temporale tra azione di dominio e disponibilità del relativo evento potrebbe dipendere dal feed.

Chiedere finestra di attesa, visibilità per attore e criterio di correlazione.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte Eventi M2M · `#/paths/~1events~1eservices/get/description`
- Fonte Eventi M2M · `#/paths/~1events~1agreements/get/description`

### INTEROP-NOT-002 · Inferenza da validare

La consegna effettiva di una notifica potrebbe dipendere da preferenze del singolo utente, tenant e canale.

Chiedere la combinazione applicabile e quale evidenza distingue consegna, visibilità e lettura.

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. La fonte offre un indizio. Serve una conferma del comportamento.
- Validazione umana · da validare
- Fonte BFF · `#/components/schemas/UserNotificationConfig`
- Fonte BFF · `#/components/schemas/TenantNotificationConfig`

## Questioni aperte

### INTEROP-ESV-Q01 · Terminologia discordante

Nella descrizione M2M v3 di unsuspendDescriptor, Active corrisponde a PUBLISHED? Quali condizioni portano a PUBLISHED, DEPRECATED o ARCHIVING?

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. Le fonti citate lasciano aperta la domanda.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1unsuspend/post/description`
- Fonte M2M v3 · `#/components/schemas/EServiceDescriptorState/enum`

### INTEROP-ESV-Q02 · Informazione mancante

Quali prerequisiti servono per pubblicare? Cosa accade alla versione precedente e quando è osservabile?

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. Le fonti citate lasciano aperta la domanda.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1publish/post/description`

### INTEROP-ESV-Q03 · Informazione mancante

Chi può richiedere, approvare e rifiutare la pubblicazione delegata? Quali stati iniziali e finali sono previsti per ogni azione?

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. Le fonti citate lasciano aperta la domanda.
- Validazione umana · da validare
- Fonte BFF · `#/paths/~1eservices~1{eServiceId}~1descriptors~1{descriptorId}~1approve/post/description`
- Fonte BFF · `#/paths/~1eservices~1{eServiceId}~1descriptors~1{descriptorId}~1reject/post/description`

### INTEROP-ESV-Q04 · Informazione mancante

Alla scadenza del periodo di grazia, quali effetti sono osservabili a catalogo, sugli accordi esistenti e sulla fruizione?

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. Le fonti citate lasciano aperta la domanda.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1scheduleArchive/post/description`

### INTEROP-ESV-Q05 · Inferenza da validare

L'annullamento associa sempre ARCHIVING a DEPRECATED e ARCHIVING_SUSPENDED a SUSPENDED? Esistono eccezioni?

- Uso in review · domanda da chiarire
- Confidenza documentale · insufficiente per una conclusione. Le fonti citate lasciano aperta la domanda.
- Validazione umana · da validare
- Fonte M2M v3 · `#/paths/~1eservices~1{eserviceId}~1descriptors~1{descriptorId}~1scheduleArchive/delete/description`
