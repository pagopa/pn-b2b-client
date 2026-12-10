# Placeholder delle PA mittenti: ente per ambiente

Nei test Cucumber le PA mittenti si indicano con un placeholder (`Comune_1`, `Comune_2`, `Comune_Multi`, `Comune_Son`, `Comune_Son_2`, `Comune_Root`). Il placeholder indica il ruolo della PA nel test, non l'ente: l'ente dipende dalle utenze disponibili in ciascun ambiente e può cambiare da un ambiente all'altro.

Verifica del 04/12/2026.

| Placeholder | Ruolo nei test | DEV | TEST | UAT | HOTFIX |
|---|---|---|---|---|---|
| Comune_1 | PA di default | Comune di Milano | Comune di Milano | Comune di Milano | Comune di Milano |
| Comune_2 | Seconda PA | Comune di Verona | Comune di Verona | Comune di Verona | Comune di Verona |
| Comune_Multi | PA con più gruppi | Comune di Palermo | Comune di Palermo | Comune di Palermo | Comune di Palermo |
| Comune_Son | PA figlia | Uff_eFatturaPA | Uff_eFatturaPA | Ufficio per la transizione al Digitale | Uff_eFatturaPA |
| Comune_Son_2 | Seconda PA figlia | Non disponibile | Commissario Straordinario del Governo ZES Sicilia Occidentale | DISTRETTO B | Non disponibile |
| Comune_Root | PA padre | Comune di Casali del Manco | Comune di Casali del Manco | Comune di Aglientu | Comune di Casali del Manco |

Note:
- `Comune_Son_2` non è disponibile in DEV (utenza non configurata) né in HOTFIX (utenza configurata, ma l'ente non risulta tra gli enti aderenti). Gli scenari che lo usano non sono eseguibili in questi due ambienti.
- In tutti gli ambienti gli enti risultano aderenti e attivi, tranne i casi indicati sopra.

## Come aggiornare la tabella

In ogni ambiente l'ente si ricava dal senderId configurato per i test:

1. il senderId della PA è nel segreto `secretsForTests` dell'account core, alla chiave indicata sotto;
2. l'ente è la riga della tabella DynamoDB `pn-OnboardInstitutions` con `id` uguale al senderId (campo `description`).

| Placeholder | Chiave in `secretsForTests` |
|---|---|
| Comune_1 | `e2eTestSenderId1` |
| Comune_2 | `e2eTestSenderId2` |
| Comune_Multi | `e2eTestSenderIdGA` |
| Comune_Son | `e2eTestSenderIdSON` |
| Comune_Son_2 | `e2eTestSenderIdSON2` |
| Comune_Root | `e2eTestSenderIdROOT` |

Quando l'ente di un ambiente cambia, aggiornare la riga e la data della verifica.
