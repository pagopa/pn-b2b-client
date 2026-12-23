package it.pagopa.interop.authorization.service.utils;

import it.pagopa.interop.authorization.enums.KmsKeyRole;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import software.amazon.awssdk.awscore.exception.AwsErrorDetails;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

class KmsKeyResolverTest {
    private static final String KEY_ID = "1234abcd-12ab-34cd-56ef-1234567890ab";
    private static final String KEY_ARN = "arn:aws:kms:eu-south-1:111122223333:key/" + KEY_ID;

    private KmsClient kmsClient;
    private KmsKeyResolver resolver;

    @BeforeEach
    void setUp() {
        kmsClient = mock(KmsClient.class);
        resolver = new KmsKeyResolver(kmsClient);
    }

    @ParameterizedTest
    @CsvSource({"BFF, alias/interop-bff-rsa2048-qa", "MAINTENANCE, alias/interop-maintenance-rsa2048-qa"})
    void resolvesSigningKeyUsingOnlyDescribeKey(KmsKeyRole role, String alias) {
        DescribeKeyRequest request = DescribeKeyRequest.builder().keyId(alias).build();
        when(kmsClient.describeKey(request)).thenReturn(describeKeyResponse(KeyState.ENABLED));

        KmsKeyResolver.ResolvedKey resolved = resolver.resolve(role, "qa");

        assertEquals(alias, resolved.alias());
        assertEquals(KEY_ARN, resolved.kmsKeyId());
        assertEquals(KEY_ID, resolved.kid());
        assertEquals("RS256", resolved.jwtAlgorithm());
        assertEquals(SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256, resolved.kmsAlgorithm());
        verify(kmsClient).describeKey(request);
        verifyNoMoreInteractions(kmsClient);
    }

    @Test
    void buildsEnvironmentSpecificAliasForEveryRole() {
        assertEquals("alias/interop-bff-rsa2048-dev", KmsKeyRole.BFF.resolveAlias("dev"));
        assertEquals("alias/interop-rsa2048-dev", KmsKeyRole.M2M.resolveAlias("dev"));
        assertEquals("alias/interop-internal-rsa2048-dev", KmsKeyRole.INTERNAL.resolveAlias("dev"));
        assertEquals("alias/interop-maintenance-rsa2048-dev", KmsKeyRole.MAINTENANCE.resolveAlias("dev"));
    }

    @Test
    void rejectsBlankEnvironmentBeforeCallingKms() {
        assertThrows(IllegalArgumentException.class, () -> resolver.resolve(KmsKeyRole.BFF, " "));
        verifyNoMoreInteractions(kmsClient);
    }

    @ParameterizedTest
    @CsvSource({"BFF, alias/interop-bff-rsa2048-qa", "MAINTENANCE, alias/interop-maintenance-rsa2048-qa"})
    void failsClearlyWhenDescribeKeyIsDenied(KmsKeyRole role, String alias) {
        KmsException deniedException = accessDeniedException();
        DescribeKeyRequest request = DescribeKeyRequest.builder().keyId(alias).build();
        when(kmsClient.describeKey(request)).thenThrow(deniedException);

        IllegalStateException exception = assertThrows(IllegalStateException.class, () ->
                resolver.resolve(role, "qa"));

        assertTrue(exception.getMessage().contains(alias + " using kms:DescribeKey (AccessDeniedException)"));
        assertSame(deniedException, exception.getCause());
        verify(kmsClient).describeKey(request);
        verifyNoMoreInteractions(kmsClient);
    }

    @Test
    void resolvesKeyWhileItsStateIsUpdating() {
        when(kmsClient.describeKey(any(DescribeKeyRequest.class)))
                .thenReturn(describeKeyResponse(KeyState.UPDATING));

        KmsKeyResolver.ResolvedKey resolved = resolver.resolve(KmsKeyRole.BFF, "qa");

        assertEquals(KEY_ARN, resolved.kmsKeyId());
        assertEquals(KEY_ID, resolved.kid());
    }

    private DescribeKeyResponse describeKeyResponse(KeyState keyState) {
        return DescribeKeyResponse.builder()
                .keyMetadata(KeyMetadata.builder()
                        .keyId(KEY_ID)
                        .arn(KEY_ARN)
                        .keyUsage(KeyUsageType.SIGN_VERIFY)
                        .keyState(keyState)
                        .signingAlgorithms(SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256)
                        .build())
                .build();
    }

    private KmsException accessDeniedException() {
        KmsException exception = mock(KmsException.class);
        when(exception.awsErrorDetails()).thenReturn(
                AwsErrorDetails.builder().errorCode("AccessDeniedException").build());
        return exception;
    }

}
