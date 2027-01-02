# Capacity Data 1.0

Contratto tra Generate Capacity Data e il modulo Capacity Management di QE Dashboard.
Il file di scambio previsto è `capacity-data.json` nella cartella Drive del Release Planner.
Lo [schema](capacity-data.schema.json) usa JSON Schema Draft 2020-12.
L’[esempio](capacity-data.example.json) è sintetico e contiene una persona per 90 giorni.

## Contributor

La colonna Risorsa della scheda Allocazione risorse di SCHEDULAZIONE è la fonte
dell’elenco. Il generatore usa `contributors_from_calendar` sul calendario già letto.
Include anche chi non ha attività o è sempre assente. Ignora i nomi vuoti.
I manifest servono a classificare il lavoro e non aggiungono persone.

Il campo `name` conserva la prima grafia del foglio. Il campo `id` usa la chiave
del calendario condiviso, che uniforma maiuscole, accenti e spazi. Lo stesso valore
compare nei riferimenti `contributor_id` del calendario e degli avvisi.
Nomi equivalenti dopo la normalizzazione identificano una sola persona.
Un cambio di nome sostanziale cambia la chiave. Il foglio deve distinguere gli omonimi.

## Calendario

La data di generazione in Europe/Rome determina i tre mesi solari completi, dal primo
giorno del mese precedente all’ultimo del successivo, estremi inclusi. Il generatore
produce una voce per coppia persona e data. La Dashboard limita la selezione a un mese
e distingue il passato da oggi e futuro all’apertura, in Europe/Rome.

| day_type | Ore di assenza | Disponibilità netta | Regola |
|---|---:|---:|---|
| WORKING_DAY | 0–8 | 8 meno le assenze | Le ore libere sono la differenza positiva tra disponibilità e allocazioni |
| NATIONAL_HOLIDAY | 0 | 0 | Prevale sul weekend |
| WEEKEND | 0 | 0 | Sabato o domenica |
| MISSING | null | null | Data assente dalle intestazioni, esclusa dai calcoli |

Una data mancante prevale sugli altri tipi. Una cella vuota sotto una data presente
è invece valida, anche se Google Sheets omette la cella in fondo alla riga.
Le attività con disponibilità nulla generano avvisi e restano fuori dalle allocazioni.
Le ore esplicite eccedenti una disponibilità positiva restano visibili.
Calcolare le percentuali sul totale delle ore nette note. Se il denominatore è zero,
mostrare un trattino. Evidenziare le date mancanti nel periodo consultato.

## Classificazione

Una chiave di catalogo identifica un’attività. Il prefisso EX- determina EXECUTION
e viene rimosso dalla chiave. PREPARATION indica la realizzazione. OTHER indica
testo libero senza chiave e senza strategia, senza esportare il testo originale.
Usare MIXED per una strategia ambigua e UNKNOWN se mancano informazioni.
Se più release sono possibili, impostare release a null, conservare solo gli attributi
certi e segnalare AMBIGUOUS_RELEASE. Se manca un manifest usare release a null e
segnalare UNMAPPED_WORK_ITEM. Le ore si contano una volta sola.

## Verifiche

Il produttore deve controllare anche i vincoli tra record che lo schema non verifica
da solo. Gli identificativi devono essere stabili e univoci, i riferimenti risolvibili,
le coppie persona e data complete e univoche, le ore nette coerenti con le assenze.
Le date disponibili estreme e le lacune interne devono corrispondere a coverage.
Se non esiste alcuna data disponibile, conservare l’ultimo dataset valido e segnalare
il fallimento.

### Test locali

Dalla radice del repository, con Python 3.13, installare le dipendenze del
workflow ed eseguire i test del contratto e della pubblicazione simulata.

```bash
python3 -m pip install -r tools/generators/management/requirements.txt
python3 -m unittest discover -s tools/generators/management/contract
```

I test simulano le risposte di Drive e non richiedono credenziali Google.

## Generate Capacity Data

Il workflow `.github/workflows/generate-capacity-data.yml` sostituisce la prova
dimostrativa. Su develop legge una volta la scheda Allocazione risorse con il
secret GOOGLE_SERVICE_ACCOUNT_JSON, indicizza i manifest locali SEND e INTEROP
(esclusi i draft, incluse le release chiuse) e genera il JSON in memoria.
La colonna Risorsa deve essere identificabile dall’intestazione. Nessuna chiamata
a Jira. La classificazione usa la chiave prodotto e la QE Epic come riferimenti
alternativi. Se una sola strategia è compatibile con il ruolo TA o TM della persona,
si usa quella. Un test di carico rimane compatibile con entrambi i ruoli.

### Destinatari autorizzati

Configurare il secret GitHub Actions `CAPACITY_DRIVE_ALLOWLIST` prima del merge.
La prima riga deve contenere l’indirizzo Google del proprietario del file.
Se solo il proprietario e il service account devono avere accesso, basta quella riga.
Il service account configurato in `drive.py` è già autorizzato come unico editor.
Ogni riga successiva autorizza un lettore individuale oppure un gruppo di lettori
con prefisso `group:`. Esempio fittizio con due lettori facoltativi

```text
owner@example.org
reader@example.org
group:team@example.org
```

La lista non modifica le condivisioni Drive. Il generatore confronta tipo, indirizzo
e ruolo sia prima della lettura sia prima della scrittura. Richiede il proprietario
e il service account e blocca destinatari aggiuntivi non approvati, indirizzi
mancanti, ruoli diversi, trasferimenti di proprietà pendenti e permessi eliminati.
Non espande i gruppi, la cui composizione deve essere verificata separatamente.
Il controllo non revoca l’accesso a snapshot già presenti su Drive.
I log non elencano gli indirizzi e il file non viene salvato negli artifact.

### Prova e pubblicazione

- Manuale con entrambi gli input disattivati. Genera e valida i dati reali, usa
  `drive.readonly` per leggere il file di destinazione e stampa conteggi aggregati.
- Per la prima verifica dello scope ristretto dopo il merge, eseguire
  `gh workflow run generate-capacity-data.yml --ref develop -f probe_drive_file=true`.
  La prova usa `drive.file` e impedisce la scrittura anche se si seleziona
  contemporaneamente `publish`. Verifica la lettura dei metadati e del contenuto,
  senza provare la PATCH.
- Manuale con `publish=true` e prova disattivata, oppure schedulato dal lunedì
  al venerdì alle 23:00 Europe/Rome. Usa esclusivamente `drive.file`, aggiorna
  lo stesso file e lo rilegge per confronto. Non passa allo scope completo se
  l’accesso fallisce. La prima pubblicazione sostituisce i dati dimostrativi.
  La condivisione manuale del file va verificata con questo scope.
- La Dashboard richiede una verifica separata dei destinatari prima di allargare
  l’accesso al deployment. L’elenco qui configurato governa solo la pubblicazione.

Se la copertura è parziale viene pubblicato un calendario con date MISSING.
Senza date nel periodo o senza contributor la generazione fallisce prima della
scrittura. Il file di destinazione deve contenere il segnaposto `{}` oppure un
dataset valido, anche dimostrativo. La prova sul contenuto precedente impedisce
di sostituire dati estranei o più recenti. Anche in sola lettura, il generatore
verifica due volte i permessi e controlla che la versione sia invariata.
Per il file in Il mio Drive servono `canShare` e un elenco di permessi non vuoto
limitato a utenti e gruppi. Se manca un ETag forte, la verifica fallisce.
La scrittura usa sempre `If-Match`. In caso di HTTP 412 il workflow si ferma
senza ritentare la scrittura. Un errore
dopo l’upload richiede una verifica su Drive, perché il contenuto può essere
già cambiato. Nessun ripristino automatico.
