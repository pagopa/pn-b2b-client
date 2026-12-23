package it.pagopa.pn.interop.cucumber.steps.voucher;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import it.pagopa.interop.authorization.enums.KmsKeyRole;
import it.pagopa.interop.authorization.enums.M2MRole;
import it.pagopa.interop.authorization.service.utils.KeyPairGeneratorUtil;
import it.pagopa.interop.authorization.service.utils.KmsKeyResolver;
import it.pagopa.interop.authorization.service.utils.voucher.VoucherService;
import it.pagopa.interop.authorization.service.utils.voucher.domain.ClientAssertionOptions;
import it.pagopa.interop.authorization.service.utils.voucher.domain.ClientAssertionOptions.ClientType;
import it.pagopa.interop.authorization.service.utils.voucher.domain.VoucherRequest;
import it.pagopa.interop.authorization.service.utils.voucher.domain.VoucherResponse;
import it.pagopa.interop.common.IHttpExecutor;
import it.pagopa.interop.conf.InteropClientConfigs;
import it.pagopa.pn.interop.cucumber.steps.SharedStepsContext;
import it.pagopa.pn.interop.cucumber.steps.common.AuditTokenContext;

import java.security.KeyPair;
import software.amazon.awssdk.services.kms.KmsClient;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

public class VoucherGenerationM2MSteps {

    private final SharedStepsContext sharedStepsContext;
    private final VoucherService voucherService;
    private final IHttpExecutor httpCallExecutor;
    private final InteropClientConfigs interopClientConfigs;
    private final KmsVoucherSignatureVerifier signatureVerifier;

    /** Wires the voucher steps to the shared scenario state and the real KMS client. */
    public VoucherGenerationM2MSteps(
        SharedStepsContext sharedStepsContext,
        VoucherService voucherService,
        InteropClientConfigs interopClientConfigs,
        KmsClient kmsClient,
        KmsKeyResolver keyResolver
    ) {
        this.sharedStepsContext = sharedStepsContext;
        this.voucherService = voucherService;
        this.httpCallExecutor = sharedStepsContext.getHttpCallExecutor();
        this.interopClientConfigs = interopClientConfigs;
        this.signatureVerifier = new KmsVoucherSignatureVerifier(kmsClient, keyResolver);
    }

    @When("l'utente richiede la generazione del voucher M2M")
    public void voucherGenerationM2M() {
        ClientAssertionOptions assertionOptions = ClientAssertionOptions.builder()
            .clientType(ClientType.API)
            .clientId(sharedStepsContext.getClientCommonContext().getFirstClient().toString())
            .publicKey(sharedStepsContext.getClientCommonContext().getClientPublicKeyAsObj())
            .privateKey(sharedStepsContext.getClientCommonContext().getClientPrivateKeyAsObj())
            .build();
        String clientAssertion = this.voucherService.createClientAssertion(assertionOptions);

        VoucherRequest voucherRequest = VoucherRequest.builder()
            .clientId(sharedStepsContext.getClientCommonContext().getFirstClient().toString())
            .clientAssertion(clientAssertion)
            .build();
        httpCallExecutor.performCall(() -> voucherService.requestVoucher(voucherRequest));

        sharedStepsContext.getAuditTokenContext().setToken(
            AuditTokenContext.TokenType.CLIENT_ASSERTION, clientAssertion
        );
    }

    /** Checks the signature and the expected profile on the access token returned by the server. */
    @Then("il voucher di profilo {string} e' firmato con la chiave KMS M2M")
    public void verifyM2MVoucherSignature(String profile) {
        M2MRole expectedProfile = M2MRole.valueOf(profile);
        assertTrue(httpCallExecutor.getResponseStatus().is2xxSuccessful(), "Emissione del voucher non riuscita");
        VoucherResponse voucher = new ObjectMapper().convertValue(httpCallExecutor.getResponse(), VoucherResponse.class);
        assertNotNull(voucher, "Risposta di emissione del voucher assente");
        assertEquals("Bearer", voucher.getTokenType());

        var claims = signatureVerifier.verify(voucher.getAccessToken(), KmsKeyRole.M2M,
                interopClientConfigs.getEnvironment());
        if (expectedProfile == M2MRole.M2M_ADMIN) {
            assertEquals("m2m-admin", claims.getClaim("role"));
            assertEquals(sharedStepsContext.getClientCommonContext().getAdminId().toString(),
                    claims.getClaim("adminId"));
        } else {
            assertNotEquals("m2m-admin", claims.getClaim("role"));
            assertNull(claims.getClaim("adminId"), "Un voucher M2M standard non deve avere adminId");
        }
    }

    @When("l'utente richiede la generazione del voucher M2M indicando il primo client ma con la chiave caricata nel secondo")
    public void voucherGenerationM2MSecondClient() {
        ClientAssertionOptions assertionOptions = ClientAssertionOptions.builder()
            .clientType(ClientType.API)
            .clientId(sharedStepsContext.getClientCommonContext().getFirstClient().toString())
            .publicKey(sharedStepsContext.getClientCommonContext().getNewClientPublicKeyAsObj())
            .privateKey(sharedStepsContext.getClientCommonContext().getNewClientPrivateKeyAsObj())
            .build();
        String clientAssertion = this.voucherService.createClientAssertion(assertionOptions);

        VoucherRequest voucherRequest = VoucherRequest.builder()
            .clientId(sharedStepsContext.getClientCommonContext().getFirstClient().toString())
            .clientAssertion(clientAssertion)
            .build();
        httpCallExecutor.performCall(() -> voucherService.requestVoucher(voucherRequest));
    }

    @When("l'utente richiede la generazione del voucher M2M con una chiave associata a nessun client")
    public void voucherGenerationM2MWithUnboundKey() {
        String keyType = "RSA";
        KeyPair keyPair = KeyPairGeneratorUtil.createKeyPair(keyType, 2048);
        ClientAssertionOptions assertionOptions = ClientAssertionOptions.builder()
            .clientType(ClientType.API)
            .clientId(sharedStepsContext.getClientCommonContext().getFirstClient().toString())
            .publicKey(keyPair.getPublic())
            .privateKey(keyPair.getPrivate())
            .build();
        String clientAssertion = this.voucherService.createClientAssertion(assertionOptions);

        VoucherRequest voucherRequest = VoucherRequest.builder()
            .clientId(sharedStepsContext.getClientCommonContext().getFirstClient().toString())
            .clientAssertion(clientAssertion)
            .build();
            httpCallExecutor.performCall(() -> voucherService.requestVoucher(voucherRequest));
    }
}