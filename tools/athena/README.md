# Athena — preparazione della review PST

Primo passo: identifica la QA Epic nei manifest locali e legge il PST dal
riferimento locale `origin/pst-output`. Non effettua chiamate di rete.

```bash
python3 -m pip install -r tools/athena/requirements.txt
python3 tools/athena/prepare.py QA-19843
```

Il comando restituisce metadati JSON: QA Epic, key Jira del work item di
prodotto, repository e branch QA (`qa_repo` e `qa_branch`), prodotto, release,
manifest e commit del PST. La funzione `prepare`
restituisce anche il testo del PST per i passi successivi.

Repository e branch QA sono riportati come dichiarati nel manifest (null se
assenti): questo passo non ne verifica l'esistenza e non recupera le modifiche.

La ricerca comprende tutte le release, incluse quelle chiuse. Più occorrenze
della QA Epic sono un errore: nessuna viene scelta implicitamente.
Il prodotto deve essere SEND o INTEROP e corrispondere alla cartella del manifest.
Per i manifest storici con product assente o vuoto, Athena ricava il prodotto
dalla cartella send o interop. La verifica del Product su Jira resta attiva.
PST assente, vuoto o non leggibile e dati obbligatori mancanti interrompono il comando.

Il PST è letto dal commit risolto all'inizio della lettura; manifest e PST hanno
un'impronta SHA-256 per identificare gli input effettivi. I riferimenti Git devono
essere già aggiornati dal chiamante: il comando non esegue fetch.

Per preparare il contesto completo, usa le credenziali Jira già configurate
come `JIRA_CLOUD_ID` e `JIRA_API_TOKEN`. Indica la cartella che contiene
`send-model.md` e/o `interop-model.md`.

Il layer semantico è facoltativo. Se il file del prodotto è assente, la review
prosegue con copertura, chiarezza e verificabilità. Il risultato segnala che
la coerenza di dominio non è stata valutata e la provenienza registra un hash
del layer pari a null. Un file presente ma vuoto o non leggibile causa un errore.
La cartella predefinita è `tools/athena/models`.

```bash
python3 tools/athena/context.py QA-19843 --model-dir /percorso/ai/modelli
```

Il comando restituisce un JSON con prompt, PST, layer selezionato e descrizione
originale della card Jira, anche quando Jira la restituisce come documento
strutturato. Una card senza descrizione è rappresentata con `null`.
Il prodotto viene dal manifest e deve coincidere con il campo Product della
QA Epic su Jira. Il JSON include il contenuto della card, quindi va trattato
come materiale di lavoro interno.

## Contesto usato per la review

Athena passa a Copilot i seguenti materiali.

1. **Prompt di review**, versionato in `review-prompt.md`, con criteri di
   copertura, coerenza di dominio, verificabilità e chiarezza.
2. **PST della QA Epic**, recuperato dal branch `pst-output` a uno specifico
   commit. Per esempio, `pst_QA-19843.md`.
3. **Card Jira del work item di prodotto**, identificata dal campo `id` del
   manifest, con titolo, descrizione e data di aggiornamento. Per esempio,
   `PIN-11206`.
4. **Metadati del manifest**, comprendenti QA Epic, work item di prodotto,
   prodotto, release, stato della release, percorso e impronta del manifest.
   Sono inclusi anche commit, percorso e impronta del PST.
5. **Riferimenti al repository e al branch QA**, come `qe_suit` e
   `feature/QA-19843`. Athena include diff e contenuto dei file modificati, fissando il commit QA.
   La base è quella della PR aperta, quando identificabile, altrimenti develop.
   Il budget è di 200.000 caratteri e i file esclusi sono segnalati.
   I file invariati, incluse eventuali step definition, non vengono inclusi automaticamente.
6. **Layer semantico del prodotto**, se disponibile, selezionato automaticamente
   tra `send-model.md` e `interop-model.md` in base al prodotto del manifest.
   Athena passa il contenuto Markdown e la sua impronta. Se manca, la review
   dichiara che la coerenza di dominio non è stata valutata.

Il campo **Product della QA Epic su Jira** serve a verificare la coerenza con
il manifest prima di invocare Copilot.

Athena recupera le pagine Confluence direttamente collegate nella descrizione
Jira sul dominio pagopa.atlassian.net, usando CONFLUENCE_API_TOKEN e JIRA_CLOUD_ID
già configurati per SDP. Sono supportati link con /pages/ID, pageId e link brevi
/wiki/x/ quando risolvibili. Include titolo, versione, impronta e contenuto
storage della pagina, preservando tabelle e collegamenti. Legge al massimo
10 link e 150.000 caratteri per pagina, segnalando tagli e accessi falliti.
Allegati, macro da espandere, pagine collegate indirettamente e contenuti Figma
restano fuori dal recupero automatico.

Nella prima review riuscita di QA-19843 il layer semantico era assente.

Verifiche locali:

```bash
python3 -m unittest discover -s tools/athena/tests
```
