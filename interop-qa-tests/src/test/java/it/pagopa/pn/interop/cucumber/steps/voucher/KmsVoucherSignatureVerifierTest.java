package it.pagopa.pn.interop.cucumber.steps.voucher;

import it.pagopa.interop.authorization.enums.KmsKeyRole;
import it.pagopa.interop.authorization.service.utils.KmsKeyResolver;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import software.amazon.awssdk.core.SdkBytes;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.KmsException;
import software.amazon.awssdk.services.kms.model.KmsInvalidSignatureException;
import software.amazon.awssdk.services.kms.model.MessageType;
import software.amazon.awssdk.services.kms.model.VerifyRequest;
import software.amazon.awssdk.services.kms.model.VerifyResponse;

import static it.pagopa.interop.authorization.service.utils.KmsKeyResolver.KMS_SIGNING_ALGORITHM;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class KmsVoucherSignatureVerifierTest {
    private static final String ALIAS = "alias/interop-rsa2048-qa";
    private static final String ARN = "arn:aws:kms:eu-south-1:123456789012:key/test-m2m";
    private static final String SIGNING_INPUT = base64Url("{\"alg\":\"RS256\",\"kid\":\"other-key\"}")
            + "." + base64Url("{ \"sub\" : \"client-id\" }");
    private static final String TOKEN = SIGNING_INPUT + "." + base64Url("signature");
    private static final VerifyRequest REQUEST = VerifyRequest.builder()
            .keyId(ARN)
            .signingAlgorithm(KMS_SIGNING_ALGORITHM)
            .messageType(MessageType.RAW)
            .message(SdkBytes.fromUtf8String(SIGNING_INPUT))
            .signature(SdkBytes.fromUtf8String("signature"))
            .build();

    private final KmsClient kmsClient = mock(KmsClient.class);
    private final KmsKeyResolver keyResolver = mock(KmsKeyResolver.class);
    private final KmsVoucherSignatureVerifier verifier = new KmsVoucherSignatureVerifier(kmsClient, keyResolver);

    @BeforeEach
    void setUp() {
        when(keyResolver.resolve(KmsKeyRole.M2M, "qa")).thenReturn(
                new KmsKeyResolver.ResolvedKey(ALIAS, ARN, "test-m2m", "RS256", KMS_SIGNING_ALGORITHM));
    }

    @Test
    void verifiesOriginalSigningInputAgainstExpectedKeyRegardlessOfKid() {
        when(kmsClient.verify(REQUEST)).thenReturn(VerifyResponse.builder().signatureValid(true).build());

        assertEquals("client-id", verifier.verify(TOKEN, KmsKeyRole.M2M, "qa").getSubject());
    }

    @Test
    void rejectsInvalidSignature() {
        when(kmsClient.verify(REQUEST)).thenThrow(KmsInvalidSignatureException.builder().build());

        assertThrows(AssertionError.class, () -> verifier.verify(TOKEN, KmsKeyRole.M2M, "qa"));
    }

    @Test
    void surfacesKmsFailureSeparatelyFromInvalidSignature() {
        var denied = KmsException.builder().statusCode(403).build();
        when(kmsClient.verify(REQUEST)).thenThrow(denied);

        var exception = assertThrows(IllegalStateException.class, () -> verifier.verify(TOKEN, KmsKeyRole.M2M, "qa"));
        assertSame(denied, exception.getCause());
    }

    @Test
    void rejectsUnexpectedAlgorithmWithoutCallingVerify() {
        String wrongAlgorithm = base64Url("{\"alg\":\"RS512\"}") + "." + base64Url("{}") + ".c2ln";

        assertThrows(AssertionError.class, () -> verifier.verify(wrongAlgorithm, KmsKeyRole.M2M, "qa"));
        verifyNoInteractions(kmsClient);
    }

    private static String base64Url(String value) {
        return Base64.getUrlEncoder().withoutPadding().encodeToString(value.getBytes(StandardCharsets.UTF_8));
    }
}
