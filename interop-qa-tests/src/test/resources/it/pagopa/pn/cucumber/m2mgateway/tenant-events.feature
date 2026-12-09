@m2m-events @m2m-events-tenant
Feature: Eventi M2M degli aderenti

  @certifiedAttribute @noparallel
  Scenario: [M2M_TENANT_EVENTS_01] L'assegnazione di un attributo certificato genera un evento per il tenant destinatario
    Given l'utente è un "admin" di "PA2"
    And PA2 ha già creato 1 attributo CERTIFIED
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente assegna a "PA1" l'attributo certificato precedentemente creato
    Then si ottiene status code 204
    And "PA1" visualizza l'evento TenantCertifiedAttributeAssigned con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantCertifiedAttributeAssigned appena trovato

  @certifiedAttribute @noparallel
  Scenario: [M2M_TENANT_EVENTS_02] La revoca di un attributo certificato genera un evento per il tenant destinatario
    Given l'utente è un "admin" di "PA2"
    And "PA2" ha creato un attributo certificato e lo ha assegnato a "PA1"
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente revoca l'attributo precedentemente creato e assegnato a PA1
    Then si ottiene status code 204
    And "PA1" visualizza l'evento TenantCertifiedAttributeRevoked con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantCertifiedAttributeRevoked appena trovato

  @noparallel
  Scenario: [M2M_TENANT_EVENTS_06] L'autodichiarazione genera l'evento di assegnazione di un attributo dichiarato
    Given l'utente è un "admin" di "PA1"
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When "PA1" ha già dichiarato un attributo
    Then "PA1" visualizza l'evento TenantDeclaredAttributeAssigned con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantDeclaredAttributeAssigned appena trovato

  @noparallel
  Scenario: [M2M_TENANT_EVENTS_07] La revoca di un attributo dichiarato genera un evento per il tenant
    Given l'utente è un "admin" di "PA1"
    And "PA1" ha già dichiarato un attributo
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente revoca l'attributo precedentemente dichiarato
    Then si ottiene status code 204
    And "PA1" visualizza l'evento TenantDeclaredAttributeRevoked con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantDeclaredAttributeRevoked appena trovato

  @m2m-events-tenant-delegation @deleghe1 @deleghe2
  Scenario Outline: [M2M_TENANT_EVENTS_<id>] Il tenant rende disponibile la ricezione di deleghe in <ambito>
    Given l'utente è un "admin" di "PA2"
    And l'ente "PA2" parte senza disponibilità a ricevere deleghe
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'ente "PA2" concede la disponibilità a ricevere deleghe in <ambito>
    Then si ottiene status code 204
    And "PA2" visualizza l'evento <evento> con:
      | field    | value          |
      | tenantId | :tenantId(PA2) |
    And "PA3" visualizza l'evento <evento> appena trovato

    Examples:
      | id | ambito     | evento                              |
      | 08 | fruizione  | TenantDelegatedConsumerFeatureAdded |
      | 10 | erogazione | TenantDelegatedProducerFeatureAdded |

  @m2m-events-tenant-delegation @deleghe1 @deleghe2
  Scenario Outline: [M2M_TENANT_EVENTS_<id>] Il tenant rimuove la disponibilità a ricevere deleghe in <ambito>
    Given l'utente è un "admin" di "PA2"
    And l'ente "PA2" parte senza disponibilità a ricevere deleghe
    And l'ente "PA2" concede la disponibilità a ricevere deleghe in <ambito>
    And si ottiene status code 204
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'ente "PA2" rimuove con successo la disponibilità a ricevere deleghe in "<ambito>"
    Then "PA2" visualizza l'evento <evento> con:
      | field    | value          |
      | tenantId | :tenantId(PA2) |
    And "PA3" visualizza l'evento <evento> appena trovato

    Examples:
      | id | ambito     | evento                                |
      | 09 | fruizione  | TenantDelegatedConsumerFeatureRemoved |
      | 11 | erogazione | TenantDelegatedProducerFeatureRemoved |

  @m2m-events-tenant-mail @noparallel
  Scenario: [M2M_TENANT_EVENTS_12] L'inserimento di una mail di contatto genera un evento per il tenant
    Given l'utente è un "admin" di "PA1"
    And l'utente conserva la mail di contatto iniziale del proprio ente di test
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente richiede una operazione di aggiunta di una mail di contatto senza description
    Then la response ha status code 204
    And "PA1" visualizza l'evento TenantMailAdded con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantMailAdded appena trovato

  @m2m-events-tenant-mail @noparallel
  Scenario: [M2M_TENANT_EVENTS_13] L'eliminazione della mail di contatto di test genera un evento per il tenant
    Given l'utente è un "admin" di "PA1"
    And l'utente conserva la mail di contatto iniziale del proprio ente di test
    And l'utente richiede una operazione di aggiunta di una mail di contatto senza description
    And la response ha status code 204
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente elimina la mail di contatto di test appena inserita
    Then la response ha status code 204
    And "PA1" visualizza l'evento TenantMailDeleted con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantMailDeleted appena trovato

  @m2m-events-tenant-mail @m2m-events-tenant-contact-absence @noparallel
  Scenario: [M2M_TENANT_EVENTS_17] L'aggiunta di una mail non rende visibile l'evento TenantContactAdded
    Given l'utente è un "admin" di "PA1"
    And l'utente conserva la mail di contatto iniziale del proprio ente di test
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente richiede una operazione di aggiunta di una mail di contatto senza description
    Then la response ha status code 204
    And "PA1" non visualizza l'evento TenantContactAdded con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" non visualizza l'evento TenantContactAdded con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |

  @m2m-events-tenant-mail @m2m-events-tenant-contact-absence @noparallel
  Scenario: [M2M_TENANT_EVENTS_18] La cancellazione di una mail non rende visibile l'evento TenantContactDeleted
    Given l'utente è un "admin" di "PA1"
    And l'utente conserva la mail di contatto iniziale del proprio ente di test
    And l'utente richiede una operazione di aggiunta di una mail di contatto senza description
    And la response ha status code 204
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente elimina la mail di contatto di test appena inserita
    Then la response ha status code 204
    And "PA1" non visualizza l'evento TenantContactDeleted con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" non visualizza l'evento TenantContactDeleted con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |

  @noparallel
  Scenario: [M2M_TENANT_EVENTS_14] L'assegnazione di un attributo verificato genera un evento per il fruitore
    Given l'utente è un "admin" di "PA1"
    And "PA1" ha già creato un attributo verificato
    And "PA1" ha già creato un e-service in stato "PUBLISHED" che richiede quegli attributi con approvazione "MANUAL"
    And "PA2" ha una richiesta di fruizione in stato "PENDING" per quell'e-service
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente assegna a "PA2" l'attributo verificato precedentemente creato
    Then si ottiene status code 204
    And "PA2" visualizza l'evento TenantVerifiedAttributeAssigned con:
      | field    | value          |
      | tenantId | :tenantId(PA2) |
    And "PA3" visualizza l'evento TenantVerifiedAttributeAssigned appena trovato

  @noparallel
  Scenario: [M2M_TENANT_EVENTS_15] L'impostazione della scadenza di un attributo verificato genera un evento per il fruitore
    Given l'utente è un "admin" di "PA1"
    And "PA1" ha già creato un attributo verificato
    And "PA1" ha già creato un e-service in stato "PUBLISHED" che richiede quegli attributi con approvazione "MANUAL"
    And "PA2" ha una richiesta di fruizione in stato "PENDING" per quell'e-service
    And "PA1" ha già verificato l'attributo verificato a "PA2"
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente richiede l'aggiornamento di quell'attributo di "PA2" con una data di scadenza nel futuro
    Then si ottiene status code 204
    And "PA2" visualizza l'evento TenantVerifiedAttributeExpirationUpdated con:
      | field    | value          |
      | tenantId | :tenantId(PA2) |
    And "PA3" visualizza l'evento TenantVerifiedAttributeExpirationUpdated appena trovato

  @noparallel
  Scenario: [M2M_TENANT_EVENTS_16] La revoca di un attributo verificato genera un evento per il fruitore
    Given l'utente è un "admin" di "PA1"
    And "PA1" ha già creato un attributo verificato
    And "PA1" ha già creato un e-service in stato "PUBLISHED" che richiede quegli attributi con approvazione "MANUAL"
    And "PA2" ha una richiesta di fruizione in stato "PENDING" per quell'e-service
    And "PA1" ha già verificato l'attributo verificato a "PA2"
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente revoca l'attributo precedentemente verificato
    Then si ottiene status code 204
    And "PA2" visualizza l'evento TenantVerifiedAttributeRevoked con:
      | field    | value          |
      | tenantId | :tenantId(PA2) |
    And "PA3" visualizza l'evento TenantVerifiedAttributeRevoked appena trovato
