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
python3 -m pip install -r tools/generators/management/requirements-test.txt
python3 -m unittest discover -s tools/generators/management/contract
```

I test simulano le risposte di Drive e non richiedono credenziali Google.

## Prova manuale di pubblicazione

Dopo il merge su develop, avviare Test Capacity Data Publishing su develop.
Il workflow usa il secret esistente GOOGLE_SERVICE_ACCOUNT_JSON. Non legge lo spreadsheet.
Il controllo predefinito usa lo scope drive.readonly. Con publish_demo attivo usa
lo scope drive, limitando le richieste al solo ID del file di prova. Il codice non
crea file e non modifica i permessi. L’account deve poter modificare il file indicato.

Il test accetta soltanto il segnaposto `{}` o i byte già prodotti dalla stessa demo.
Ricontrolla la versione e usa If-Match se Drive restituisce un ETag. Evitare modifiche
concorrenti durante la prova. Dopo la scrittura il file contiene i dati sintetici
con run_id demo. Escludere questo dataset dalla visualizzazione operativa.
