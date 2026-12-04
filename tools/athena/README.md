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

Verifiche locali:

```bash
python3 -m unittest discover -s tools/athena/tests
```
