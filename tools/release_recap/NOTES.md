# Release Recap

## Obiettivo

Riepilogare le release attive ed evidenziare ciò che richiede attenzione,
senza introdurre una seconda approvazione del PST. La review rimane nella
PR dei feature file; la proposta Review your PST è stata abbandonata.
Non è prevista una copia approvata dei PST su develop/pst/.

## Controlli proposti per la prima versione

- QA Epic e work item mancanti o duplicati nei manifest attivi.
- Branch QA mancanti nel repository configurato dal manifest.
- PST mancanti su pst-output e integrità rispetto allo stato salvato.
- PST potenzialmente non aggiornati rispetto agli input correnti.
- Warning sulle fonti mancanti già presenti nei PST.
- PR dei branch QA: draft, review richiesta, modifiche richieste, approvate.
- Esito e data delle ultime generazioni PST e SDP.

Il riepilogo deve distinguere warning, errori operativi e dati non disponibili,
e includere link a PST, branch, PR e run. Non deve dedurre l'assenza di scenari
dalla sola mancanza di un PST né equiparare un PST presente a un PST approvato.

## Calendario risorse

Integrata la lettura in sola lettura del foglio `2026 Allocazione risorse`
con il service account di Gateboard. Confronta realizzazione dei test pianificata e
stima del manifest, date e persone. Distingue l'esecuzione EX-. Il recap usa
la prima data pianificata come riferimento per gli avvisi. Anche per le date
trascorse, il calendario da solo non certifica l'avvio del lavoro né il tempo
effettivamente impiegato. Sono disponibili
filtri di periodo; senza filtri sono incluse anche le allocazioni storiche.
Il termine superato invita alla verifica, senza certificare un ritardo reale.

## Da riprendere nel Performance & Capacity Management

Ogni componente del team aggiorna tempestivamente la propria pianificazione
quando cambiano priorità, impegni o date previste. Il Principal Lead usa il
calendario aggiornato per verificare la sostenibilità degli impegni, il rispetto
delle scadenze future e l'impatto delle variazioni sulle dipendenze.

Valutare la puntualità e l'accuratezza degli aggiornamenti (Planning Discipline)
separatamente dall'aderenza al piano. Per ricostruire quando il piano è cambiato
servono versioni datate del calendario. Una differenza tra calendario, Jira e
GitHub richiede un confronto con il contributor prima di trarre conclusioni.

Nel Daily, descrivere gli scostamenti favorevoli come efficienza potenziale,
senza richiedere una consuntivazione o dedurre un risparmio effettivo.

## Da definire

Orario e canale del recap serale di produzione. La prima versione è locale
con output a console. È stata aggiunta una Action manuale con invio Slack
opzionale esplicito nel canale di prova C0CNVGFFP8T, usando SLACK_BOT_TOKEN
già presente nel repository. Nessuna scrittura su Jira prevista.
Una schedulazione serale è un'evolutiva richiesta, da configurare dopo aver
stabilito orario e destinazione.
