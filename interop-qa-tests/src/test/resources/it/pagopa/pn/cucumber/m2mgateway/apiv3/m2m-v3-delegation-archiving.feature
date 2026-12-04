@m2m-v3-delegation-manual-archiving-eservice
Feature: (M2M v3) Gestione deleghe per archiviazione manuale e-service

  @happy-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_1.1] Un ente delegato può richiedere via M2M v3 al delegante di avviare il processo di archiviazione di un e-service in delega
    Given l'ente delegato "PA2"
    And l'ente delegante "PA1"
    And "PA1" ha già creato un e-service con un descrittore in stato "<descriptorState>"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione dell'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione dell'e-service coincide con quello atteso:
      | state   | count |
      | PENDING | 1     |

    Examples:
      | descriptorState |
      | PUBLISHED       |
      | SUSPENDED       |

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_1.2] Un ente delegato può richiedere via M2M v3 al delegante di avviare il processo di archiviazione del descrittore meno recente di un e-service
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" impostando 60 giorni di preavviso
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione del vecchio descrittore coincide con quello atteso:
      | state   | count |
      | PENDING | 1     |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_1.3] Un utente con ruolo m2m NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione di un e-service in delega
    Given l'ente delegato "PA2"
    And l'ente delegante "PA1"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione dell'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    Then si ottiene response status code 403

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_1.4] Un utente con ruolo m2m NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione del descrittore meno recente di un e-service in delega
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" impostando 60 giorni di preavviso
    Then si ottiene response status code 403

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_2.1] Un ente delegante può accettare via M2M v3 la richiesta di archiviazione di un e-service inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante accetta via M2M v3 la richiesta di archiviazione relativa all'e-service "%actual"
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione dell'e-service coincide con quello atteso:
      | state    | count |
      | ACCEPTED | 1     |
    And l'e-service è in stato "ARCHIVING"
    And il descrittore con id "%actual" dell'e-service avente id "%actual" è in fase di archiviazione tramite l'archiviazione manuale dell'intero e-service

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_2.2] Un ente delegante può accettare via M2M v3 la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante accetta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual"
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione del vecchio descrittore coincide con quello atteso:
      | state    | count |
      | ACCEPTED | 1     |
    And la vecchia versione dell'e-service è in stato "ARCHIVING"
    And il vecchio descrittore con id "%actual" dell'e-service avente id "%actual" è in fase di archiviazione tramite l'archiviazione manuale del singolo descrittore

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_2.3] Un utente con ruolo m2m NON può accettare la richiesta di archiviazione di un e-service inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m
    When l'utente accetta via M2M v3 la richiesta di archiviazione relativa all'e-service "%actual"
    Then si ottiene response status code 403

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_2.4] Un utente con ruolo m2m NON può accettare la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 90 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m
    When l'utente accetta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual"
    Then si ottiene response status code 403

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_3.1] Un ente delegante può rifiutare via M2M v3 la richiesta di archiviazione di un e-service inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 120 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione delegata dell'e-service "%actual" con motivazione "QA test rejection delegation manual archiving"
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione dell'e-service coincide con quello atteso:
      | state    | count |
      | REJECTED | 1     |
    And l'e-service è in stato "PUBLISHED"

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_3.2] Un ente delegante può rifiutare via M2M v3 la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 30 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" con motivazione "QA test rejection delegation manual archiving"
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione del vecchio descrittore coincide con quello atteso:
      | state    | count |
      | REJECTED | 1     |
    And l'e-service è in stato "PUBLISHED"
    And la vecchia versione dell'e-service è in stato "DEPRECATED"

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_3.3] Un utente con ruolo m2m NON può rifiutare la richiesta di archiviazione di un e-service inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione delegata dell'e-service "%actual" con motivazione "QA test rejection delegation manual archiving"
    Then si ottiene response status code 403

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_3.4] Un utente con ruolo m2m NON può rifiutare la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" con motivazione "QA test rejection delegation manual archiving"
    Then si ottiene response status code 403

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_4.1] L'ente delegato può annullare via M2M v3 la richiesta di archiviazione dell'e-service precedentemente inviata e ancora in pending
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione dell'e-service "%actual"
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione dell'e-service coincide con quello atteso:
      | state    | count |
      | PENDING  | 0     |
      | REJECTED | 0     |
      | ACCEPTED | 0     |
    And l'e-service è in stato "PUBLISHED"

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_4.2] L'ente delegato può annullare via M2M v3 la richiesta di archiviazione del descrittore meno recente precedentemente inviata e ancora in pending
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual"
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione del vecchio descrittore coincide con quello atteso:
      | state    | count |
      | PENDING  | 0     |
      | REJECTED | 0     |
      | ACCEPTED | 0     |
    And la vecchia versione dell'e-service è in stato "DEPRECATED"
    And la versione più recente dell'e-service è in stato "PUBLISHED"

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_4.3] Un utente con ruolo m2m NON può annullare via M2M v3 la richiesta di archiviazione dell'e-service precedentemente inviata e ancora in pending
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione dell'e-service "%actual"
    Then si ottiene response status code 403

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_4.4] Un utente con ruolo m2m NON può annullare via M2M v3 la richiesta di archiviazione di un descrittore diverso dal più recente precedentemente inviata e ancora in pending
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual"
    Then si ottiene response status code 403

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_5.1] Un ente delegato può inviare via M2M v3 una richiesta di archiviazione dell'e-service al delegante a seguito dell'annullamento del processo di archiviazione
  Verifichiamo che l’ente delegato all’erogazione possa inviare una nuova richiesta
  di archiviazione dell’e-service dopo l’accettazione della richiesta precedente e l'annullamento
  del processo di archiviazione da parte dell'ente delegante
    Given l'ente delegato "PA2"
    And l'ente delegante "PA1"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1"
    And l'utente ha già accettato la richiesta di archiviazione per l'e-service "%actual"
    And l'utente annulla il processo di archiviazione dell'e-service con id "%actual"
    And si ottiene response status code 204
    And l'e-service è in stato "PUBLISHED"
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione dell'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione dell'e-service coincide con quello atteso:
      | state    | count |
      | PENDING  | 1     |
      | ACCEPTED | 1     |
    And l'e-service è in stato "PUBLISHED"

  @happy-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_5.2] Un ente delegato può inviare via M2M v3 una richiesta di archiviazione del singolo descrittore diverso dal più recente al delegante a seguito dell'annullamento del suo processo di archiviazione
  Verifichiamo che l’ente delegato all’erogazione possa inviare una nuova richiesta
  di archiviazione del descrittore dopo l’accettazione della richiesta precedente e l'annullamento
  del processo di archiviazione da parte dell'ente delegante
    Given l'ente delegato "PA2"
    And l'ente delegante "PA1"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1"
    And l'utente ha già rifiutato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" con motivazione "QA test"
    And la vecchia versione dell'e-service è in stato "DEPRECATED"
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" impostando 60 giorni di preavviso
    Then si ottiene response status code 200
    And lo storico M2M v3 delle richieste di archiviazione del vecchio descrittore coincide con quello atteso:
      | state    | count |
      | PENDING  | 1     |
      | REJECTED | 1     |
    And la vecchia versione dell'e-service è in stato "DEPRECATED"
    And la versione più recente dell'e-service è in stato "PUBLISHED"

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_GET_ESERVICE_DELEGATION_ARCHIVING_REQUESTS_1.1] Visualizzazione non consentita delle richieste di archiviazione da parte di un ente che non è né delegato né delegante
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    When l'utente è un "admin" di "PA3" con ruolo M2M m2m-admin
    Then l'e-service viene visualizzato senza il campo relativo alle richieste di archiviazione

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_1.1] Specificando parametri errati o mancanti, un ente delegato NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione di un e-service in delega
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione dell'e-service "<eServiceId>" specificando la motivazione "<archivingReason>" e 60 giorni di preavviso
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | archivingReason                     | statusCode |
      | %null      | QA test delegation manual archiving | 400        |
      | %random    | QA test delegation manual archiving | 404        |
      | %actual    | %null                               | 400        |
      | %actual    | %blank                              | 400        |

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_1.2] Inserendo una motivazione di archivazione con lunghezza errata, un ente delegato NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione di un e-service in delega
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione dell'e-service "%actual" specificando una motivazione di <archivingReasonLength> caratteri e 60 giorni di preavviso
    Then si ottiene response status code 400

    Examples:
      | archivingReasonLength |
      | 9                     |
      | 251                   |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_1.3] Un ente delegato NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione di un e-service in delega se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione dell'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    Then si ottiene response status code 401

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_1.4] Specificando parametri errati o mancanti, un ente delegato NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione del descrittore meno recente dell'e-service in delega
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione della vecchia versione identificata da "<descriptorId>" per l'e-service "<eServiceId>" impostando 60 giorni di preavviso
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | descriptorId | statusCode |
      | %null      | %actual      | 400        |
      | %random    | %actual      | 404        |
      | %actual    | %null        | 400        |
      | %actual    | %random      | 404        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_1.5] Un ente delegato NON può richiedere via M2M v3 al delegante di avviare il processo di archiviazione del descrittore meno recente dell'e-service in delega se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegato invia via M2M v3 al delegante una richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" impostando 60 giorni di preavviso
    Then si ottiene response status code 401

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_2.1] Specificando parametri errati o mancanti, un ente delegante NON può accettare via M2M v3 la richiesta di archiviazione di un e-service inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante accetta via M2M v3 la richiesta di archiviazione relativa all'e-service "<eServiceId>"
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | statusCode |
      | %null      | 400        |
      | %random    | 404        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_2.2] Un ente delegante NON può accettare via M2M v3 la richiesta di archiviazione di un e-service inviata dall'ente delegato se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegante accetta via M2M v3 la richiesta di archiviazione relativa all'e-service "%actual"
    Then si ottiene response status code 401

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_2.3] Specificando parametri errati o mancanti, un ente delegante NON può accettare via M2M v3 la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante accetta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "<descriptorId>" per l'e-service "<eServiceId>"
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | descriptorId | statusCode |
      | %null      | %actual      | 400        |
      | %random    | %actual      | 404        |
      | %actual    | %null        | 400        |
      | %actual    | %random      | 404        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_2.4] Un ente delegante NON può accettare via M2M v3 la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegante accetta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual"
    Then si ottiene response status code 401

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_3.1] Specificando parametri errati o mancanti, un ente delegante NON può rifiutare via M2M v3 la richiesta di archiviazione di un e-service inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione delegata dell'e-service "<eServiceId>" con motivazione "<rejectionReason>"
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | rejectionReason                        | statusCode |
      | %null      | QA test rejection delegation archiving | 400        |
      | %random    | QA test rejection delegation archiving | 404        |
      | %actual    | %null                                  | 400        |
      | %actual    | %blank                                 | 400        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_3.2] Un ente delegante NON può rifiutare via M2M v3 la richiesta di archiviazione di un e-service inviata dall'ente delegato se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione delegata dell'e-service "%actual" con motivazione "QA test rejection delegation archiving"
    Then si ottiene response status code 401

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_3.3] Specificando parametri errati o mancanti, un ente delegante NON può rifiutare via M2M v3 la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "<descriptorId>" per l'e-service "<eServiceId>" con motivazione "<rejectionReason>"
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | descriptorId | rejectionReason                        | statusCode |
      | %null      | %actual      | QA test rejection delegation archiving | 400        |
      | %random    | %actual      | QA test rejection delegation archiving | 404        |
      | %actual    | %null        | QA test rejection delegation archiving | 400        |
      | %actual    | %random      | QA test rejection delegation archiving | 404        |
      | %actual    | %actual      | %null                                  | 400        |
      | %actual    | %actual      | %blank                                 | 400        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_3.4] Un ente delegante NON può rifiutare via M2M v3 la richiesta di archiviazione del descrittore meno recente inviata dall'ente delegato se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA1" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegante rifiuta via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual" con motivazione "QA test rejection delegation archiving"
    Then si ottiene response status code 401

  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_4.1] Specificando parametri errati o mancanti, l'ente delegato NON può annullare via M2M v3 la richiesta di archiviazione dell'e-service precedentemente inviata e ancora in pending
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione dell'e-service "<eServiceId>"
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | statusCode |
      | %null      | 400        |
      | %random    | 404        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_4.2] L'ente delegato NON può annullare via M2M v3 la richiesta di archiviazione dell'e-service precedentemente inviata e ancora in pending se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per l'e-service "%actual" specificando la motivazione "QA test delegation manual archiving" e 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione dell'e-service "%actual"
    Then si ottiene response status code 401


  @sad-path
  @delegation-isolation
  Scenario Outline: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_4.3] Specificando parametri errati o mancanti, l'ente delegato NON può annullare via M2M v3 la richiesta di archiviazione del descrittore meno recente precedentemente inviata e ancora in pending
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "<descriptorId>" per l'e-service "<eServiceId>"
    Then si ottiene response status code <statusCode>

    Examples:
      | eServiceId | descriptorId | statusCode |
      | %null      | %actual      | 400        |
      | %random    | %actual      | 404        |
      | %actual    | %null        | 400        |
      | %actual    | %random      | 404        |

  @sad-path
  @delegation-isolation
  Scenario: [M2M_V3_DELEGATION_MANUAL_ARCHIVING_CONTRACT_4.4] L'ente delegato NON può annullare via M2M v3 la richiesta di archiviazione del descrittore meno recente precedentemente inviata e ancora in pending se il token di accesso utilizzato non è valido
    Given l'ente delegante "PA1"
    And l'ente delegato "PA2"
    And "PA1" ha già creato un e-service con un descrittore in stato "PUBLISHED"
    And "PA3" ha una richiesta di fruizione in stato "ACTIVE" per quell'e-service
    And "PA1" ha già pubblicato una nuova versione per quell'e-service
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in erogazione
    And l'ente delegante ha inoltrato una richiesta di delega all'ente delegato con successo
    And l'ente "PA2" accetta la delega in erogazione con successo
    And l'utente è un "admin" di "PA2"
    And l'utente ha già inviato la richiesta di archiviazione per il vecchio descrittore "%actual" dell'e-service "%actual" specificando 60 giorni di preavviso
    And l'utente è un "admin" di "PA2" con ruolo M2M m2m-admin
    And viene impostato per l'utente un token m2m non valido
    When l'utente delegato annulla via M2M v3 la richiesta di archiviazione della vecchia versione identificata da "%actual" per l'e-service "%actual"
    Then si ottiene response status code 401
