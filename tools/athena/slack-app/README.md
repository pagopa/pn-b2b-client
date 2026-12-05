# Athena su Slack

Il link apre un form con la QA Epic. Alla conferma, l’app avvia la GitHub
Action di Athena e comunica privatamente al richiedente l’esito dell’invio.
La notifica finale viene pubblicata dalla Action nel canale configurato su GitHub.

Per richiedere una review, segui la [guida all’uso da Slack](../README.md).

Dalla cartella di questa app, eseguire:

```bash
slack deploy
slack trigger create --trigger-def triggers/review_request.ts
```

Se il deploy propone già di creare il trigger, completare quel passaggio e usare
il link restituito. Il comando separato serve quando il trigger non è stato
ancora creato.

Condividere il link in un canale, quindi aprirlo da quel canale. Il trigger
ricava il canale dal messaggio o dal segnalibro di avvio.

Le associazioni locali alle app Slack e le credenziali restano escluse da Git.
