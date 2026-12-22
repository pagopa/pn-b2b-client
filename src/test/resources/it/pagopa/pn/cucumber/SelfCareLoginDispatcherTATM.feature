@authFleet @loginDispatcher
Feature: SelfCare-to-SEND Login Dispatcher
  # SRS: SelfCare-to-SEND Login Dispatcher - Epica PN-22468 [AUTH-FLEET]
  # Obiettivo: atterrare sul portale corretto in base all'institutionType dell'utente,
  # eseguendo la token exchange una sola volta.
  #
  # Fuori scope (test E2E frontend/manuali): redirect SelfCare tramite urlBo multilink
  # verso selfcare.notifichedigitali / partner.notifichedigitali / imprese.notifichedigitali.
  #
  # DA CHIARIRE prima dell'implementazione degli step:
  #  1. Come ottenere un identity token SelfCare valido in dev/test (endpoint di test, mock, chiave di firma di test).
  #  2. cxType atteso per PT, SA, SCP e comportamento sui casi di incoerenza tipo/portale (403 o accettazione).
  #  3. Disponibilita' in ambiente di enti di test GSP, SA, SCP, PT (o creazione via onboarding Kafka).
  #  4. Rimozione chiamata a selfcare institutions: verificabile solo da log (controllo manuale?).


  # ---------------------------------------------------------------------------
  # 1. institutionType corretto nel sessionToken
  # ---------------------------------------------------------------------------
  @loginDispatcher1
  Scenario Outline: [LOGIN_DISPATCHER_1] Token exchange con ente "<institutionType>" - institutionType riportato correttamente nel sessionToken
    Given SelfCare genera un identity token per un utente "admin" di un ente "<institutionType>" sul prodotto "<prodotto>"
    When viene invocata la token exchange dal portale "<portale>"
    Then la token exchange risponde con status code 200
    And il sessionToken contiene organization.institutionType "<institutionType>"

    Examples:
      | institutionType | prodotto   | portale  |
      | PA              | prod-pn    | selfcare |
      | GSP             | prod-pn    | selfcare |
      | SA              | prod-pn    | selfcare |
      | SCP             | prod-pn    | selfcare |
      | PT              | prod-pn    | partner  |
      | PG              | prod-pn-pg | imprese  |


  # ---------------------------------------------------------------------------
  # 2. cxType calcolato a partire dall'institutionType
  # ---------------------------------------------------------------------------
  @loginDispatcher2
  Scenario Outline: [LOGIN_DISPATCHER_2] Il sessionToken di un ente "<institutionType>" e' accettato dalle API del portale "<portale>"
    Given SelfCare genera un identity token per un utente "admin" di un ente "<institutionType>" sul prodotto "<prodotto>"
    And viene invocata la token exchange dal portale "<portale>"
    When viene invocata un'API BFF del portale "<portale>" con il sessionToken ottenuto
    Then la chiamata BFF risponde con status code 200

    Examples:
      | institutionType | prodotto   | portale  |
      | PA              | prod-pn    | selfcare |
      | GSP             | prod-pn    | selfcare |
      | SA              | prod-pn    | selfcare |
      | SCP             | prod-pn    | selfcare |
      | PT              | prod-pn    | partner  |
      | PG              | prod-pn-pg | imprese  |

  @loginDispatcher2
  Scenario Outline: [LOGIN_DISPATCHER_2_KO] Il sessionToken di un ente "<institutionType>" non e' accettato dalle API del portale "<portaleErrato>" - KO
    Given SelfCare genera un identity token per un utente "admin" di un ente "<institutionType>" sul prodotto "<prodotto>"
    And viene invocata la token exchange dal portale "<portale>"
    When viene invocata un'API BFF del portale "<portaleErrato>" con il sessionToken ottenuto
    Then la chiamata BFF risponde con status code 403

    Examples:
      | institutionType | prodotto   | portale  | portaleErrato |
      | PG              | prod-pn-pg | imprese  | selfcare      |
      | PA              | prod-pn    | selfcare | imprese       |
      | GSP             | prod-pn    | selfcare | imprese       |


  # ---------------------------------------------------------------------------
  # 3. Una sola token exchange per l'accesso PT
  # ---------------------------------------------------------------------------
  @loginDispatcher3
  Scenario: [LOGIN_DISPATCHER_3] Accesso PT con una sola token exchange dal portale partner
    Given SelfCare genera un identity token per un utente "admin" di un ente "PT" sul prodotto "prod-pn"
    When viene invocata la token exchange dal portale "partner"
    Then la token exchange risponde con status code 200
    And il sessionToken contiene organization.institutionType "PT"
    When viene invocata un'API BFF del portale "partner" con il sessionToken ottenuto
    Then la chiamata BFF risponde con status code 200


  # ---------------------------------------------------------------------------
  # 4. Regressione GSP (prima riportato come PA, ora GSP)
  # ---------------------------------------------------------------------------
  @loginDispatcher4
  Scenario: [LOGIN_DISPATCHER_4] Un utente GSP con institutionType GSP mantiene le funzionalita' del portale PA
    Given SelfCare genera un identity token per un utente "admin" di un ente "GSP" sul prodotto "prod-pn"
    And viene invocata la token exchange dal portale "selfcare"
    And il sessionToken contiene organization.institutionType "GSP"
    When l'utente GSP ricerca le notifiche inviate dal portale PA con il sessionToken ottenuto
    Then la chiamata BFF risponde con status code 200
    When l'utente GSP recupera il dettaglio di una notifica inviata dal portale PA con il sessionToken ottenuto
    Then la chiamata BFF risponde con status code 200


  # ---------------------------------------------------------------------------
  # 5. Regressione PG da AAR
  # ---------------------------------------------------------------------------
  @loginDispatcher5
  Scenario: [LOGIN_DISPATCHER_5] Un utente PG continua ad accedere alla notifica tramite AAR
    Given viene generata una nuova notifica
      | subject | invio notifica con cucumber |
    And destinatario Gherkin Analogic
    When la notifica viene inviata tramite api b2b dal "Comune_Multi" e si attende che lo stato diventi ACCEPTED
    And SelfCare genera un identity token per un utente "admin" di un ente "PG" sul prodotto "prod-pn-pg"
    And viene invocata la token exchange dal portale "imprese" con accesso da AAR
    Then la token exchange risponde con status code 200
    And il sessionToken contiene organization.institutionType "PG"
    And l'utente PG accede alla notifica tramite il QR code dell'AAR con il sessionToken ottenuto


  # ---------------------------------------------------------------------------
  # 6. Casi negativi sulla token exchange
  # ---------------------------------------------------------------------------
  @loginDispatcher6
  Scenario Outline: [LOGIN_DISPATCHER_6] Token exchange con identity token non valido "<caso>" - KO
    Given SelfCare genera un identity token per un utente "admin" di un ente "PA" sul prodotto "prod-pn" con "<caso>"
    When viene invocata la token exchange dal portale "selfcare"
    Then la token exchange risponde con status code <statusCode>

    # statusCode da confermare con il team (400 vs 403)
    Examples:
      | caso                           | statusCode |
      | institutionType assente        | 403        |
      | institutionType sconosciuto    | 403        |
      | institutionType manomesso a PT | 403        |
      | firma non valida               | 403        |
      | token scaduto                  | 403        |

  @loginDispatcher6
  Scenario Outline: [LOGIN_DISPATCHER_6_ORIGIN] Token exchange con ente "<institutionType>" da portale incoerente "<portale>" - KO
    # Comportamento atteso da confermare: rifiuto o accettazione
    Given SelfCare genera un identity token per un utente "admin" di un ente "<institutionType>" sul prodotto "<prodotto>"
    When viene invocata la token exchange dal portale "<portale>"
    Then la token exchange risponde con status code 403

    Examples:
      | institutionType | prodotto   | portale  |
      | PA              | prod-pn    | partner  |
      | PT              | prod-pn    | selfcare |
      | PG              | prod-pn-pg | selfcare |
      | PA              | prod-pn    | imprese  |


  # ===========================================================================
  # SEZIONE TEST MANUALI
  # ===========================================================================
  # Scenari da eseguire a mano, via browser: gli step NON vengono implementati.
  # Tag @manual @ignore: @ignore e' escluso dalle suite (es. AuthFleetTest), cosi'
  # gli scenari manuali non vengono eseguiti nonostante il tag @authFleet della feature.
  #
  # Precondizioni comuni:
  #  - ambiente di test con la nuova configurazione urlBo (multilink) attiva su SelfCare
  #  - utenze di test SelfCare con almeno un ente per tipo: PA, GSP, SA, SCP, PT, PG
  #  - un'utenza associata a piu' enti di tipo diverso (almeno un PA e un PT)
  #  - browser con DevTools aperti (tab Network con "Preserve log" attivo, tab Application)
  #  - un tool per decodificare JWT (es. jwt.io in locale o estensione del browser)
  #
  # Come verificare il sessionToken: dopo l'atterraggio, recuperarlo dalla risposta della
  # POST token-exchange nel tab Network (o dallo storage del portale) e decodificarlo.
  #
  # TODO: inserire le URL dei portali per l'ambiente di test (selfcare/partner/imprese).
  # TODO: inserire l'elenco delle utenze di test da usare per ogni tipo di ente.


  # ---------------------------------------------------------------------------
  # M1-M4. Atterraggio sul portale corretto in base all'institutionType
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual1
  Scenario: [LOGIN_DISPATCHER_MANUALE_1] Utente di un ente PT atterra direttamente sul portale partner
    # Caso dell'SRS: prima il portale PA rimandava al portale PT con una seconda token exchange
    Given l'utente ha effettuato il login nell'area riservata SelfCare
    And l'utente ha selezionato un ente di tipo PT
    When l'utente clicca sul prodotto SEND
    Then l'utente atterra sul portale partner.notifichedigitali
    And nel tab Network non risulta alcuna navigazione verso selfcare.notifichedigitali
    And nel tab Network risulta una sola chiamata POST di token exchange
    And nel sessionToken organization.institutionType vale "PT"
    And la home del portale partner mostra i dati dell'ente selezionato

  @manual @ignore @loginDispatcherManual2
  Scenario: [LOGIN_DISPATCHER_MANUALE_2] Utente di un ente PA atterra sul portale PA
    Given l'utente ha effettuato il login nell'area riservata SelfCare
    And l'utente ha selezionato un ente di tipo PA
    When l'utente clicca sul prodotto SEND
    Then l'utente atterra sul portale selfcare.notifichedigitali
    And nel tab Network risulta una sola chiamata POST di token exchange
    And nel sessionToken organization.institutionType vale "PA"
    And l'utente non viene rimandato al portale partner

  @manual @ignore @loginDispatcherManual3
  Scenario: [LOGIN_DISPATCHER_MANUALE_3] Utente di un ente GSP atterra sul portale PA con institutionType GSP
    # Prima della modifica il token SEND riportava PA anche per i GSP
    Given l'utente ha effettuato il login nell'area riservata SelfCare
    And l'utente ha selezionato un ente di tipo GSP
    When l'utente clicca sul prodotto SEND
    Then l'utente atterra sul portale selfcare.notifichedigitali
    And nel sessionToken organization.institutionType vale "GSP"
    And l'utente puo' consultare l'elenco delle notifiche inviate
    And l'utente puo' aprire il dettaglio di una notifica
    And l'utente puo' avviare la creazione di una nuova notifica

  @manual @ignore @loginDispatcherManual4
  Scenario Outline: [LOGIN_DISPATCHER_MANUALE_4] Utente di un ente "<institutionType>" atterra sul portale PA
    # SA e SCP: presenti in produzione con una sola adesione ciascuno (vedi allegato SRS)
    # TODO: verificare che esistano enti SA e SCP nell'ambiente di test
    Given l'utente ha effettuato il login nell'area riservata SelfCare
    And l'utente ha selezionato un ente di tipo "<institutionType>"
    When l'utente clicca sul prodotto SEND
    Then l'utente atterra sul portale selfcare.notifichedigitali
    And nel sessionToken organization.institutionType vale "<institutionType>"
    And le funzionalita' principali del portale PA sono disponibili

    Examples:
      | institutionType |
      | SA              |
      | SCP             |


  # ---------------------------------------------------------------------------
  # M5-M6. Persone giuridiche (regressione)
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual5
  Scenario: [LOGIN_DISPATCHER_MANUALE_5] Utente di un'impresa atterra sul portale PG da SelfCare imprese
    Given l'utente ha effettuato il login in SelfCare imprese
    And l'utente ha selezionato un'impresa aderente a SEND
    When l'utente clicca sul prodotto SEND
    Then l'utente atterra sul portale imprese.notifichedigitali
    And nel tab Network risulta una sola chiamata POST di token exchange
    And nel sessionToken organization.institutionType vale "PG"
    And l'utente puo' consultare le notifiche ricevute dall'impresa

  @manual @ignore @loginDispatcherManual6
  Scenario: [LOGIN_DISPATCHER_MANUALE_6] Utente di un'impresa accede a una notifica dal QR code dell'AAR
    # Vincolo SRS: PG deve continuare a poter accedere anche da AAR
    Given esiste una notifica destinata a un'impresa con AAR generato
    And l'utente non ha una sessione attiva su SEND
    When l'utente apre il link del QR code presente nell'AAR
    And l'utente completa il login tramite SelfCare imprese
    Then l'utente atterra sul portale imprese.notifichedigitali
    And viene mostrato direttamente il dettaglio della notifica dell'AAR
    And nel sessionToken organization.institutionType vale "PG"


  # ---------------------------------------------------------------------------
  # M7. Lingua
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual7
  Scenario Outline: [LOGIN_DISPATCHER_MANUALE_7] La lingua scelta in SelfCare viene mantenuta sul portale "<portale>"
    # Il link SelfCare passa la lingua nel frammento: #selfCareToken=<IdentityToken>&lang=<lang>
    Given l'utente ha impostato la lingua "<lang>" nell'area riservata SelfCare
    And l'utente ha selezionato un ente di tipo "<institutionType>"
    When l'utente clicca sul prodotto SEND
    Then l'utente atterra sul portale "<portale>"
    And il portale e' mostrato in lingua "<lang>"

    # TODO: confermare le lingue supportate da SelfCare e dai portali
    Examples:
      | institutionType | portale                    | lang |
      | PA              | selfcare.notifichedigitali | it   |
      | PA              | selfcare.notifichedigitali | en   |
      | PT              | partner.notifichedigitali  | it   |
      | PT              | partner.notifichedigitali  | en   |
      | PG              | imprese.notifichedigitali  | en   |


  # ---------------------------------------------------------------------------
  # M8. Utente con piu' enti
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual8
  Scenario: [LOGIN_DISPATCHER_MANUALE_8] Utente associato a un ente PA e a un ente PT accede a entrambi in sequenza
    Given l'utente e' associato in SelfCare sia a un ente PA sia a un ente PT
    And l'utente ha effettuato il login nell'area riservata SelfCare
    When l'utente seleziona l'ente PA e clicca sul prodotto SEND
    Then l'utente atterra sul portale selfcare.notifichedigitali con i dati dell'ente PA
    When l'utente torna all'area riservata SelfCare
    And l'utente seleziona l'ente PT e clicca sul prodotto SEND
    Then l'utente atterra sul portale partner.notifichedigitali con i dati dell'ente PT
    And nel sessionToken organization.institutionType vale "PT"
    And non sono visibili dati dell'ente PA
    # TODO: verificare anche il cambio ente dal menu del portale, se presente


  # ---------------------------------------------------------------------------
  # M9-M11. Comportamento della sessione nel browser
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual9
  Scenario Outline: [LOGIN_DISPATCHER_MANUALE_9] Dopo l'atterraggio sul portale "<portale>" il ricaricamento pagina non ripete la token exchange
    Given l'utente e' atterrato sul portale "<portale>" partendo da SelfCare
    When l'utente ricarica la pagina
    Then l'utente resta autenticato sul portale "<portale>"
    And nel tab Network non risulta una nuova chiamata POST di token exchange
    And l'URL nella barra degli indirizzi non contiene piu' il selfCareToken

    Examples:
      | portale                    |
      | selfcare.notifichedigitali |
      | partner.notifichedigitali  |
      | imprese.notifichedigitali  |

  @manual @ignore @loginDispatcherManual10
  Scenario: [LOGIN_DISPATCHER_MANUALE_10] Logout dal portale partner riporta all'area riservata SelfCare
    Given l'utente di un ente PT e' atterrato sul portale partner.notifichedigitali
    When l'utente effettua il logout dal portale
    Then la sessione SEND viene chiusa
    And l'utente viene rimandato all'area riservata SelfCare
    And usando il tasto indietro del browser l'utente non rientra nel portale senza un nuovo login
    # TODO: confermare la pagina di destinazione del logout per il portale partner

  @manual @ignore @loginDispatcherManual11
  Scenario: [LOGIN_DISPATCHER_MANUALE_11] Il selfCareToken non viene inviato in chiaro al server
    # Il token viaggia nel frammento dell'URL (dopo #), che il browser non invia al server
    Given l'utente ha selezionato un ente di tipo PA nell'area riservata SelfCare
    When l'utente clicca sul prodotto SEND
    Then nel tab Network la richiesta della pagina del portale non contiene il selfCareToken nella query string
    And il selfCareToken compare solo nel body della chiamata POST di token exchange


  # ---------------------------------------------------------------------------
  # M12-M14. Casi anomali
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual12
  Scenario Outline: [LOGIN_DISPATCHER_MANUALE_12] Accesso al portale con selfCareToken "<caso>" - KO
    # Si apre a mano l'URL del portale con il frammento #selfCareToken=...&lang=it
    Given l'utente dispone di un selfCareToken "<caso>"
    When l'utente apre l'URL del portale PA con quel selfCareToken nel frammento
    Then la token exchange viene rifiutata
    And l'utente non accede al portale
    And viene mostrata una pagina di errore o l'utente viene rimandato al login
    # TODO: confermare il comportamento atteso (pagina di errore vs redirect a SelfCare)

    Examples:
      | caso                     |
      | scaduto                  |
      | manomesso                |
      | assente (frammento vuoto)|
      | gia' utilizzato          |

  @manual @ignore @loginDispatcherManual13
  Scenario Outline: [LOGIN_DISPATCHER_MANUALE_13] Token di un ente "<institutionType>" usato sul portale sbagliato "<portale>"
    # Simula un link o un segnalibro errato: si copia l'URL di atterraggio e si cambia il dominio
    Given l'utente dispone di un selfCareToken valido di un ente "<institutionType>"
    When l'utente apre l'URL del portale "<portale>" con quel selfCareToken nel frammento
    Then l'utente non accede alle funzionalita' del portale "<portale>"
    # TODO: definire il comportamento atteso (errore, redirect al portale corretto o accesso consentito)

    Examples:
      | institutionType | portale                    |
      | PA              | partner.notifichedigitali  |
      | PT              | selfcare.notifichedigitali |
      | PG              | selfcare.notifichedigitali |

  @manual @ignore @loginDispatcherManual14
  Scenario: [LOGIN_DISPATCHER_MANUALE_14] Utente PT che usa ancora il vecchio link verso il portale PA
    # Prima della modifica il portale PA rimandava gli enti PT al portale partner.
    # Con la nuova soluzione la logica PT dovrebbe sparire dal portale PA.
    Given l'utente dispone di un selfCareToken valido di un ente PT
    When l'utente apre l'URL del portale PA con quel selfCareToken nel frammento
    Then viene annotato il comportamento osservato
    # TODO: chiarire con il frontend se il vecchio redirect PA -> PT resta come fallback o viene rimosso


  # ---------------------------------------------------------------------------
  # M15. Ruoli
  # ---------------------------------------------------------------------------
  @manual @ignore @loginDispatcherManual15
  Scenario Outline: [LOGIN_DISPATCHER_MANUALE_15] Utente con ruolo "<ruolo>" di un ente "<institutionType>" atterra sul portale corretto
    Given l'utente ha ruolo "<ruolo>" su un ente di tipo "<institutionType>" in SelfCare
    When l'utente seleziona l'ente e clicca sul prodotto SEND
    Then l'utente atterra sul portale "<portale>"
    And il menu e le funzionalita' disponibili corrispondono al ruolo "<ruolo>"

    # TODO: confermare i ruoli SelfCare disponibili per SEND per ogni tipo di ente
    Examples:
      | institutionType | ruolo     | portale                    |
      | PA              | admin     | selfcare.notifichedigitali |
      | PA              | operatore | selfcare.notifichedigitali |
      | PT              | admin     | partner.notifichedigitali  |
      | PT              | operatore | partner.notifichedigitali  |
      | GSP             | operatore | selfcare.notifichedigitali |
