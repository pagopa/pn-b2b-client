# Athena su Slack

Il link apre un form con la QA Epic. Alla conferma, l’app avvia la GitHub
Action di Athena e comunica privatamente al richiedente l’esito dell’invio.
La notifica finale viene pubblicata dalla Action nel canale configurato su GitHub.

Per richiedere una review, segui la [guida all’uso da Slack](../README.md).
Per configurare l’app, consulta le [variabili richieste per il deploy](../ARCHITETTURA.md#app-slack).

Dalla cartella di questa app, eseguire:

```bash
slack deploy
```

Configura le variabili dell’app distribuita. `GITHUB_DISPATCH_TOKEN` deve poter
avviare il workflow nel repository GitHub. Per un token fine-grained assegna
il permesso **Actions: Read and write** su quel repository.
`ATHENA_GITHUB_REF` indica il branch o tag su cui eseguire il workflow.
Per l’installazione su `develop`:

```bash
slack env set GITHUB_DISPATCH_TOKEN "$GITHUB_DISPATCH_TOKEN" --app deployed
slack env set ATHENA_GITHUB_REF develop --app deployed
```

Imposta il token nella sessione del terminale prima del comando. Per una prova
con `slack run`, configura le stesse variabili nel file locale `.env`.

Se il deploy propone di creare il trigger, usa il link restituito. Altrimenti,
se il trigger è ancora da creare, esegui:

```bash
slack trigger create --trigger-def triggers/review_request.ts
```

Condividere il link in un canale, quindi aprirlo da quel canale. Il trigger
ricava il canale dal messaggio o dal segnalibro di avvio.

Mantieni `.slack/config.json`, `.slack/apps.json` e `.env` nella copia locale.
