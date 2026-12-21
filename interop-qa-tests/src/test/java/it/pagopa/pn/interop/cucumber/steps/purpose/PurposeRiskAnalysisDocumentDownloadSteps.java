package it.pagopa.pn.interop.cucumber.steps.purpose;

import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import it.pagopa.interop.authorization.service.identity.IdentityService;
import it.pagopa.interop.authorization.service.utils.PollingService;
import it.pagopa.interop.common.IHttpExecutor;
import it.pagopa.interop.generated.openapi.clients.bff.model.*;
import it.pagopa.interop.purpose.domain.CreatedEserviceVersion;
import it.pagopa.interop.purpose.service.IPurposeApiClient;
import it.pagopa.pn.interop.cucumber.steps.ClientTokenConfigurator;
import it.pagopa.pn.interop.cucumber.steps.SharedStepsContext;
import it.pagopa.pn.interop.cucumber.steps.datapreparationservice.BFFDataPreparationService;
import it.pagopa.pn.interop.cucumber.utility.CommonUtils;
import org.junit.jupiter.api.Assertions;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static java.util.Objects.nonNull;

public class PurposeRiskAnalysisDocumentDownloadSteps {
    private final ClientTokenConfigurator clientTokenConfigurator;
    private final SharedStepsContext sharedStepsContext;
    private final IHttpExecutor httpCallExecutor;
    private final IdentityService identityService;
    private final CommonUtils commonUtils;
    private final BFFDataPreparationService dataPreparationService;

    private List<PurposeVersion> purposeVersions;

    public PurposeRiskAnalysisDocumentDownloadSteps(ClientTokenConfigurator clientTokenConfigurator,
                                                    SharedStepsContext sharedStepsContext,
                                                    CommonUtils commonUtils,
                                                    BFFDataPreparationService dataPreparationService) {
        this.clientTokenConfigurator = clientTokenConfigurator;
        this.sharedStepsContext = sharedStepsContext;
        this.httpCallExecutor = sharedStepsContext.getHttpCallExecutor();
        this.identityService = sharedStepsContext.getIdentityService();
        this.commonUtils = commonUtils;
        this.dataPreparationService = dataPreparationService;
    }

    @When("l'utente scarica il documento di analisi del rischio")
    public void userDownloadRiskAnalysis() {
        clientTokenConfigurator.setBearerToken(sharedStepsContext.getUserToken());
        IPurposeApiClient purposeApiClient = clientTokenConfigurator.getPurposeApiClient();
        UUID purposeId = sharedStepsContext.getPurposeCommonContext().getPurposeIdAsUUID();
        UUID expectedVersionId = UUID.fromString(sharedStepsContext.getPurposeCommonContext().getVersionId());

        Purpose getPurposeResponse = PollingService.makePolling(
                () -> purposeApiClient.getPurpose(purposeId),
                res -> res != null && res.getCurrentVersion() != null
                        && expectedVersionId.equals(res.getCurrentVersion().getId())
                        && nonNull(res.getCurrentVersion().getSignedContract())
                        && nonNull(res.getCurrentVersion().getSignedContract().getId()),
                "Non è stato prodotto il documento di analisi del rischio per la versione " + expectedVersionId,
                181,
                1000L
        );
        commonUtils.assertValidResponse();
        purposeVersions = getPurposeResponse.getVersions();

        UUID signedDocumentId = Optional.ofNullable(getPurposeResponse.getCurrentVersion())
                .map(PurposeVersion::getSignedContract)
                .map(PurposeVersionSignedDocument::getId)
                .orElseThrow(() -> new IllegalStateException("Alla purpose non è associato alcun documento di analisi del rischio"));


        httpCallExecutor.performCall(
                () -> purposeApiClient.getRiskAnalysisDocument(
                        purposeId,
                        getPurposeResponse.getCurrentVersion().getId(),
                        signedDocumentId
                )
        );

        sharedStepsContext.getRiskAnalysisCommonContext().setSignedRiskAnalysisDocumentId(signedDocumentId);
    }

    @Given("l'utente ha già aggiornato finalità rispettando le stime di carico per quell'e-service")
    public void userUpdatePurposeWithCorrectThreshold() {
        CreatedEserviceVersion createdEserviceVersion = dataPreparationService.createNewPurposeVersion(
                UUID.fromString(sharedStepsContext.getPurposeCommonContext().getPurposeId()),
                new PurposeVersionSeed().dailyCalls(49)
        );
        sharedStepsContext.getPurposeCommonContext().setVersionId(createdEserviceVersion.getCurrentVersionId().toString());
    }

    @Then("si ottiene status code {int} e un documento diverso")
    public void verifiyStatusCodeAndDocument(int statusCode) {
        Assertions.assertEquals(statusCode, httpCallExecutor.getResponseStatus().value());

        int length = purposeVersions.size();
        Assertions.assertNotEquals(purposeVersions.get(length - 1).getSignedContract().getId(),
                purposeVersions.get(length - 2).getSignedContract().getId());
    }

}
