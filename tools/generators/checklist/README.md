# Generate Checklist

Una pagina Confluence per release e una tabella per ambiente di validazione.

## GitHub Actions

Avviare **Generate Checklist** manualmente. Usare `single`, `interop` e `2.26.0`
per la prima prova. Con `all-active` vengono selezionati entrambi i prodotti.
Il workflow genera e aggiorna il perimetro in `in-progress`. In `execution` il perimetro
è congelato. La prima esecuzione con scrittura in questo stato rimuove gli avvisi
STRATEGY CHANGED dalle checklist esistenti e aggiorna la data solo se necessario.
Non crea pagine e non interroga Jira.

Con `dry_run` attivo (predefinito) il job legge Jira e Confluence e stampa le
modifiche previste. Disattivarlo per creare o aggiornare la pagina.
Il workflow riutilizza la variabile `JIRA_CLOUD_ID` e i secret `JIRA_API_TOKEN`
e `CONFLUENCE_API_TOKEN` del workflow SDP. Non sono previste esecuzioni automatiche.

| Prodotto | ID cartella | Esempio di titolo |
| --- | --- | --- |
| INTEROP | 1595572264 | 2.26.0 INTEROP - QA Checklist |
| SEND | 1391984859 | ga26q4.b SEND - QA Checklist |

### Aggiornamenti

La data di **Ultimo aggiornamento** indica quando il generatore ha prodotto la versione
della checklist (ora italiana). A parità di contenuto il job conserva la data e non
pubblica una nuova versione. Le modifiche manuali non aggiornano questa data.

La pagina riporta le istruzioni per il Ready To Prod e due riquadri con le regole
di compilazione. Ogni tabella contiene una riga di ambiente anche con un solo Quality Gate.
Al primo aggiornamento delle pagine precedenti, il generatore riconosce e sostituisce
l’introduzione standard e aggiorna il layout. Se l’introduzione non è riconoscibile,
il job si ferma per evitare di sovrascrivere testo manuale.

- Le righe nuove partono da ⏳. Il generatore aggiorna soltanto il contenuto della
  cella Work item e strategia. Conserva le altre cinque celle e le note di rilascio.
- Per ciascun ambiente e ID Prodotto, il generatore abbina prima le strategie identiche.
  Se restano una sola strategia dedicata attiva da rimuovere e una sola da aggiungere,
  aggiorna la stessa riga. Mostra STRATEGY CHANGED con la strategia precedente e
  segnala nel log di rivalutare le evidenze. Anche un esito ✅ resta invariato.
  Se la strategia cambia di nuovo, l’avviso riporta l’ultima strategia sostituita.
- Le NRT STANDARD aggregate e le righe già REMOVED sono escluse dagli abbinamenti
  per cambio strategia. Nei casi ambigui si mantengono rimozioni e aggiunte separate.
  Il generatore non fonde righe già pubblicate con evidenze potenzialmente diverse.
- Una riga fuori perimetro mantiene i dati con il badge REMOVED e lo sfondo grigio.
  Se rientra, recupera la stessa riga. Verificare che gli esiti precedenti siano ancora validi.
- Se cambia il gruppo di una NRT, la riga condivisa elenca i work item correnti.
  Il job segnala di rivalutare le evidenze. Se il gruppo si svuota, la riga diventa REMOVED.
- Evitare di rinominare la pagina, rimuovere le ancore, cambiare le intestazioni o
  spostare la pagina. La riconciliazione usa il titolo, la cartella e le ancore.
  La protezione è applicativa e non impedisce modifiche manuali in Confluence.
- Una struttura non riconosciuta o un conflitto di versione interrompe la scrittura.
  Verificare la pagina e ripetere il dry run prima di rilanciare il job.

## Test locali

Dalla radice del repository, con Python 3.13, eseguire i test senza credenziali.

```sh
python3 -m pip install -r tools/generators/checklist/requirements.txt
python3 -m unittest discover -s tools/generators/checklist/tests
```

## Regole

Ogni chiave tra `dev` e `prod`
nell'ordine di `release.delivery` genera una sezione completa anche se la data è vuota.
La data indica l’inizio della sessione di validazione in quell’ambiente. Se manca,
la checklist mostra «da definire».
Per ogni ambiente il generatore raggruppa separatamente NRT TA STANDARD e NRT TM STANDARD
e crea una riga per ogni altra coppia distinta di ID Prodotto e strategia.
L'identificativo tecnico dipende dall'ambiente e dalla strategia, con l'ID Prodotto
per le righe dedicate. Le date e la composizione dei gruppi non modificano la chiave.

Il QE può motivare una verifica non ripetuta nelle note. Se mancano gli estremi
di delivery, gli ambienti intermedi, i work item o le strategie, il workflow
interrompe la pubblicazione della release.

## Titoli dei work item

Il generatore usa il campo `title` del manifest e recupera da Jira il `summary`
una volta per ogni chiave senza titolo. In caso di errore o titoli mancanti,
il workflow interrompe la pubblicazione della release anche in modalità `dry_run`.
