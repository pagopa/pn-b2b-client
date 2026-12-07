package it.pagopa.pn.interop.cucumber.steps.tenant;

import io.cucumber.java.After;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import it.pagopa.interop.authorization.service.identity.IdentityService;
import it.pagopa.interop.common.IHttpExecutor;
import it.pagopa.interop.generated.openapi.clients.bff.model.Mail;
import it.pagopa.interop.generated.openapi.clients.bff.model.MailKind;
import it.pagopa.interop.generated.openapi.clients.bff.model.MailSeed;
import it.pagopa.pn.interop.cucumber.steps.ClientTokenConfigurator;
import it.pagopa.pn.interop.cucumber.steps.SharedStepsContext;
import it.pagopa.pn.interop.cucumber.steps.datapreparationservice.BFFDataPreparationService;
import org.junit.jupiter.api.Assertions;
import org.springframework.http.ResponseEntity;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Objects;
import java.util.Optional;
import java.util.Random;
import java.util.UUID;

public class TenantMailUpsertSteps {
    private final ClientTokenConfigurator clientTokenConfigurator;
    private final SharedStepsContext sharedStepsContext;
    private final BFFDataPreparationService dataPreparationService;
    private final IdentityService identityService;
    private final IHttpExecutor httpCallExecutor;
    private String email;
    private ContactMailSnapshot originalContactMail;

    private record ContactMailSnapshot(String tenantType, UUID tenantId, String address, String description) {}

    public TenantMailUpsertSteps(ClientTokenConfigurator clientTokenConfigurator,
                                 SharedStepsContext sharedStepsContext,
                                 BFFDataPreparationService dataPreparationService) {
        this.clientTokenConfigurator = clientTokenConfigurator;
        this.sharedStepsContext = sharedStepsContext;
        this.dataPreparationService = dataPreparationService;
        this.identityService = sharedStepsContext.getIdentityService();
        this.httpCallExecutor = sharedStepsContext.getHttpCallExecutor();
    }

    @Given("{string} ha già inserito una mail di contatto")
    public void addContactEmail(String tenantType) {
        email = String.format("%dtest@pagopa.it", new Random().nextInt());
        UUID tenantId = identityService.getOrganizationId(tenantType);
        httpCallExecutor.performCall(
                () -> dataPreparationService.addEmailToTenant(tenantId, new MailSeed().address(email).description("test description"))
        );
    }

    @When("l'utente richiede una operazione di aggiunta di una mail di contatto con description")
    public void addContactEmailWithDescription() {
        clientTokenConfigurator.setBearerToken(sharedStepsContext.getUserToken());
        UUID tenantId = identityService.getOrganizationId(sharedStepsContext.getTenantType());
        httpCallExecutor.performCall(
                () -> clientTokenConfigurator.getTenantsApi().addTenantMail(tenantId,
                        new MailSeed().kind(MailKind.CONTACT_EMAIL).address(String.format("%s@pagopa.it", sharedStepsContext.getTestSeed())).description("test description")
                )
        );
    }

    @When("l'utente richiede una operazione di aggiunta di una mail di contatto senza description")
    public void addContactEmailWithoutDescription() {
        clientTokenConfigurator.setBearerToken(sharedStepsContext.getUserToken());
        email = String.format("%d%d@pagopa.it", sharedStepsContext.getTestSeed(), new Random().nextInt());
        UUID tenantId = identityService.getOrganizationId(sharedStepsContext.getTenantType());
        dataPreparationService.addEmailToTenant(tenantId, new MailSeed().kind(MailKind.CONTACT_EMAIL).address(email));
    }

    /** Saves the contact mail that the event scenario may temporarily replace. */
    @Given("l'utente conserva la mail di contatto iniziale del proprio ente di test")
    public void saveOriginalContactMail() {
        clientTokenConfigurator.setBearerToken(sharedStepsContext.getUserToken());
        String tenantType = sharedStepsContext.getTenantType();
        UUID tenantId = identityService.getOrganizationId(tenantType);
        Mail current = getContactMail(tenantId);
        originalContactMail = new ContactMailSnapshot(tenantType, tenantId,
                current == null ? null : current.getAddress(),
                current == null ? null : current.getDescription());
    }

    /** Deletes only the contact mail created by this scenario. */
    @When("l'utente elimina la mail di contatto di test appena inserita")
    public void deleteScenarioContactMail() {
        ContactMailSnapshot snapshot = Objects.requireNonNull(originalContactMail, "Snapshot della mail non acquisito");
        withMailTenantToken(snapshot, () -> {
            Mail current = getContactMail(snapshot.tenantId());
            Assertions.assertTrue(isScenarioContactMail(current), "La mail di contatto non appartiene allo scenario");
            deleteContactMail(snapshot.tenantId(), current.getAddress());
        });
    }

    /** Restores the initial contact mail without overwriting an unrelated address. */
    @After("@m2m-events-tenant-mail")
    public void restoreOriginalContactMail() {
        if (originalContactMail == null || email == null) {
            return;
        }
        ContactMailSnapshot snapshot = originalContactMail;
        withMailTenantToken(snapshot, () -> {
            Mail current = getContactMail(snapshot.tenantId());
            if (current != null && Objects.equals(snapshot.address(), current.getAddress())) {
                Assertions.assertTrue(Objects.equals(snapshot.description(), current.getDescription()),
                        "La descrizione della mail iniziale è cambiata durante lo scenario");
                return;
            }
            if (current != null) {
                Assertions.assertTrue(isScenarioContactMail(current),
                        "La mail di contatto è cambiata durante lo scenario; ripristino non eseguito");
            }
            if (snapshot.address() != null) {
                dataPreparationService.addEmailToTenant(snapshot.tenantId(),
                        new MailSeed().address(snapshot.address()).description(snapshot.description()));
            } else if (current != null) {
                deleteContactMail(snapshot.tenantId(), current.getAddress());
            }
        });
    }

    private Mail getContactMail(UUID tenantId) {
        return clientTokenConfigurator.getTenantsApi().getTenant(tenantId).getContactMail();
    }

    private boolean isScenarioContactMail(Mail mail) {
        return email != null && mail != null && email.equals(mail.getAddress());
    }

    private void deleteContactMail(UUID tenantId, String address) {
        String mailId = contactMailId(address);
        httpCallExecutor.performCall(
                () -> clientTokenConfigurator.getTenantsApi().deleteTenantMailWithHttpInfo(tenantId, mailId),
                ResponseEntity::getStatusCode
        );
        var status = httpCallExecutor.getResponseStatus();
        Assertions.assertEquals(204, status.value(), () -> "Eliminazione della mail di contatto fallita: " + status);
        sharedStepsContext.getPollingService().makePolling(
                () -> clientTokenConfigurator.getTenantsApi().getTenant(tenantId),
                tenant -> tenant.getContactMail() == null,
                "La mail di contatto non è stata rimossa dal read model");
    }

    private static String contactMailId(String address) {
        // Il BFF non espone l'id: tenant-process lo calcola dall'indirizzo validato.
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(address.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 non disponibile", e);
        }
    }

    private void withMailTenantToken(ContactMailSnapshot snapshot, Runnable action) {
        String previousToken = clientTokenConfigurator.getLastToken();
        try {
            clientTokenConfigurator.setBearerToken(identityService.getToken(snapshot.tenantType(), null));
            action.run();
        } finally {
            clientTokenConfigurator.setBearerToken(previousToken);
        }
    }

    @When("l'utente richiede una operazione di aggiornamento della mail di contatto senza description")
    public void updateContactEmailWithoutDescription() {
        addContactEmailWithoutDescription();
    }

    @When("l'utente richiede una operazione di aggiunta della stessa mail di contatto già inserita")
    public void addSameContactEmailAlreadyPresent() {
        clientTokenConfigurator.setBearerToken(sharedStepsContext.getUserToken());
        UUID tenantId = identityService.getOrganizationId(sharedStepsContext.getTenantType());
        httpCallExecutor.performCall(
                () -> clientTokenConfigurator.getTenantsApi().addTenantMail(tenantId, new MailSeed().kind(MailKind.CONTACT_EMAIL).address(email))
        );
    }

    @Then("si ottiene status code {int} e la mail è stata aggiornata e non aggiunta")
    public void verifyStatusCodeAndMailAdded(int statusCode) {
        UUID tenantId = identityService.getOrganizationId(sharedStepsContext.getTenantType());
        sharedStepsContext.getPollingService().makePolling(
                () -> clientTokenConfigurator.getTenantsApi().getTenant(tenantId),
                res -> Optional.ofNullable(res.getContactMail()).map(Mail::getAddress).filter(address -> address.equals(email)).isPresent(),
                "Tenant with desired email address not found!"
        );
        Assertions.assertEquals(statusCode, httpCallExecutor.getResponseStatus().value());
    }

    @Then("aspetta che si aggiorni il readmodel")
    public void waitReadModelUpdate() throws InterruptedException {
        Thread.sleep(3000);
    }
}
