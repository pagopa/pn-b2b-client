# Layer semantico Interop 0.1.0

Ciclo di vita della versione di un e-service nei canali BFF e M2M v3. La baseline identifica le fonti contrattuali. Per release diverse, verificare l'applicabilità del singolo criterio.

Baseline `develop` · `76d274926ee6f0a5d33a41e6b888919d3b189e50`

Cita l’ID e verifica il canale prima di formulare un rilievo contrattuale. Usa le questioni aperte per chiedere chiarimenti. Le regole funzionali del Developer Portal saranno integrate quando disponibili.

## Fonti

- [BFF](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/bffApi.yml)
- [M2M v3](https://github.com/pagopa/interop-be-monorepo/blob/76d274926ee6f0a5d33a41e6b888919d3b189e50/packages/api-clients/open-api/m2mGatewayApiV3.yml)

## Concetti, attori e relazioni

- **E-service** — Risorsa che identifica il servizio. Il percorso API della versione contiene sia l'identificativo dell'e-service sia descriptorId.
- **Versione (descriptor)** — Risorsa identificata da descriptorId nel contesto dell'e-service. Le operazioni del pilota agiscono sulla singola versione.
- **Erogatore e fruitore** — Ruoli distinti rispetto all'e-service. Le autorizzazioni per le singole transizioni restano da verificare.
- **Delegante e delegato** — Attori del flusso di delega. Il BFF espone approvazione e rifiuto di una nuova versione delegata. La matrice dei permessi è da verificare.

## Stati esposti

`DRAFT`, `PUBLISHED`, `DEPRECATED`, `SUSPENDED`, `ARCHIVED`, `WAITING_FOR_APPROVAL`, `ARCHIVING`, `ARCHIVING_SUSPENDED`.

## Criteri per la review dei PST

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
