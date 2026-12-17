@m2m-events-tenant @m2m-events-tenant-discrete @certifiedDiscreteAttributeFlagOn @certifiedAttribute @noparallel
Feature: Eventi M2M degli attributi certificati discreti degli aderenti

  Scenario: [M2M_TENANT_EVENTS_03] L'assegnazione di un attributo certificato discreto genera un evento per il tenant destinatario
    Given l'utente è un "admin" di "GSP"
    And GSP ha già creato 1 attributo CERTIFIED_DISCRETE
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente assegna a "PA1" l'attributo certificato discreto precedentemente creato con un valore discreto di 100
    Then si ottiene status code 204
    And "PA1" visualizza l'evento TenantCertifiedDiscreteAttributeAssigned con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantCertifiedDiscreteAttributeAssigned appena trovato

  Scenario: [M2M_TENANT_EVENTS_04] La revoca di un attributo certificato discreto genera un evento per il tenant destinatario
    Given l'utente è un "admin" di "GSP"
    And GSP ha già creato 1 attributo CERTIFIED_DISCRETE
    And l'utente assegna a "PA1" l'attributo certificato discreto precedentemente creato con un valore discreto di 100
    And l'attributo certificato discreto è assegnato a "PA1" e ha il valore discreto di 100
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente revoca a "PA1" l'attributo certificato discreto precedentemente creato e assegnato
    Then si ottiene status code 204
    And "PA1" visualizza l'evento TenantCertifiedDiscreteAttributeRevoked con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantCertifiedDiscreteAttributeRevoked appena trovato

  Scenario: [M2M_TENANT_EVENTS_05] La modifica del valore certificato discreto genera un evento per il tenant destinatario
    Given l'utente è un "admin" di "GSP"
    And GSP ha già creato 1 attributo CERTIFIED_DISCRETE
    And l'utente assegna a "PA1" l'attributo certificato discreto precedentemente creato con un valore discreto di 100
    And l'attributo certificato discreto è assegnato a "PA1" e ha il valore discreto di 100
    And si memorizza il riferimento temporale degli eventi prima della modifica
    When l'utente tenta la modifica dell'attributo certificato discreto precedentemente creato con un valore discreto di 150 a "PA1"
    Then si ottiene status code 204
    And l'attributo certificato discreto è assegnato a "PA1" e ha il valore discreto di 150
    And "PA1" visualizza l'evento TenantCertifiedDiscreteAttributeUpdated con:
      | field    | value          |
      | tenantId | :tenantId(PA1) |
    And "PA3" visualizza l'evento TenantCertifiedDiscreteAttributeUpdated appena trovato
