package it.pagopa.interop.authorization.service.utils;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import it.pagopa.interop.authorization.enums.KmsKeyRole;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.interfaces.RSAPublicKey;
import java.util.Base64;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import software.amazon.awssdk.core.SdkBytes;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.DescribeKeyRequest;
import software.amazon.awssdk.services.kms.model.DescribeKeyResponse;
import software.amazon.awssdk.services.kms.model.GetPublicKeyRequest;
import software.amazon.awssdk.services.kms.model.GetPublicKeyResponse;
import software.amazon.awssdk.services.kms.model.KeyMetadata;
import software.amazon.awssdk.services.kms.model.KeyState;
import software.amazon.awssdk.services.kms.model.KeyUsageType;
import software.amazon.awssdk.services.kms.model.KmsException;
import software.amazon.awssdk.services.kms.model.SigningAlgorithmSpec;
import software.amazon.awssdk.awscore.exception.AwsErrorDetails;

class KmsKeyResolverTest {
    private static final String KEY_ID = "kms-key-id";

    private KmsClient kmsClient;
    private KmsKeyResolver resolver;
    private RSAPublicKey publicKey;
    private Map<String, KmsKeyResolver.WellKnownKey> wellKnownKeys;

    @BeforeEach
    void setUp() throws Exception {
        kmsClient = org.mockito.Mockito.mock(KmsClient.class);
        resolver = new KmsKeyResolver(kmsClient);
        KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
        generator.initialize(2048);
        KeyPair keyPair = generator.generateKeyPair();
        publicKey = (RSAPublicKey) keyPair.getPublic();

        wellKnownKeys = Map.of(KEY_ID, new KmsKeyResolver.WellKnownKey(
                KEY_ID,
                "RS256",
                encode(publicKey.getModulus().toByteArray()),
                encode(publicKey.getPublicExponent().toByteArray())
        ));
        when(kmsClient.describeKey(any(DescribeKeyRequest.class))).thenReturn(describeKeyResponse());
        when(kmsClient.getPublicKey(any(GetPublicKeyRequest.class))).thenReturn(getPublicKeyResponse(KEY_ID));
    }

    @Test
    void resolvesAliasAndChecksPublishedPublicKey() {
        String kid = wellKnownKeys.keySet().iterator().next();

        KmsKeyResolver.ResolvedKey resolved = resolver.resolve(
                KmsKeyRole.USER, "qa", null, null, wellKnownKeys);

        assertEquals("alias/interop-bff-rsa2048-qa", resolved.alias());
        assertEquals(kid, resolved.kid());
        assertEquals(SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256, resolved.kmsAlgorithm());
        verify(kmsClient).describeKey(any(DescribeKeyRequest.class));
        verify(kmsClient).getPublicKey(any(GetPublicKeyRequest.class));
    }

    @Test
    void buildsEnvironmentSpecificAliasForEveryRole() {
        assertEquals("alias/interop-bff-rsa2048-dev", KmsKeyRole.USER.resolveAlias(null, "dev"));
        assertEquals("alias/interop-rsa2048-dev", KmsKeyRole.M2M.resolveAlias(null, "dev"));
        assertEquals("alias/interop-internal-rsa2048-dev", KmsKeyRole.INTERNAL.resolveAlias(null, "dev"));
        assertEquals("alias/interop-maintenance-rsa2048-dev", KmsKeyRole.MAINTENANCE.resolveAlias(null, "dev"));
    }

    @Test
    void usesConfiguredKidWhenDescribeKeyIsDenied() {
        KmsException deniedException = accessDeniedException();
        when(kmsClient.describeKey(any(DescribeKeyRequest.class)))
                .thenThrow(deniedException);
        String kid = wellKnownKeys.keySet().iterator().next();

        KmsKeyResolver.ResolvedKey resolved = resolver.resolve(
                KmsKeyRole.USER, "qa", null, kid, wellKnownKeys);

        assertEquals(kid, resolved.kid());
    }

    @Test
    void failsClearlyWhenDescribeKeyIsDeniedAndNoFallbackKidIsConfigured() {
        KmsException deniedException = accessDeniedException();
        when(kmsClient.describeKey(any(DescribeKeyRequest.class)))
                .thenThrow(deniedException);

        IllegalStateException exception = assertThrows(IllegalStateException.class, () ->
                resolver.resolve(KmsKeyRole.MAINTENANCE, "qa", null, null, wellKnownKeys));

        assertTrue(exception.getMessage().contains("kms:DescribeKey was denied"));
        assertTrue(exception.getMessage().contains("interop.kms.kid.maintenance"));
    }

    @Test
    void failsWhenResolvedKidIsNotPublishedInJwks() {
        Map<String, KmsKeyResolver.WellKnownKey> otherKey = Map.of(
                "other-key-id",
                new KmsKeyResolver.WellKnownKey(
                        "other-key-id",
                        "RS256",
                        encode(publicKey.getModulus().toByteArray()),
                        encode(publicKey.getPublicExponent().toByteArray())
                )
        );
        IllegalStateException exception = assertThrows(IllegalStateException.class, () ->
                resolver.resolve(KmsKeyRole.USER, "qa", null, null, otherKey));

        assertTrue(exception.getMessage().contains("is not published by the remote JWKS"));
    }

    @Test
    void failsWhenPublishedPublicKeyDoesNotMatchKmsPublicKey() {
        String kid = wellKnownKeys.keySet().iterator().next();
        KmsKeyResolver.WellKnownKey mismatchedKey = new KmsKeyResolver.WellKnownKey(
                kid,
                "RS256",
                encode(new byte[] {1}),
                encode(new byte[] {3})
        );

        IllegalStateException exception = assertThrows(IllegalStateException.class, () ->
                resolver.resolve(KmsKeyRole.USER, "qa", null, null, Map.of(kid, mismatchedKey)));

        assertTrue(exception.getMessage().contains("does not match JWKS"));
    }

    private DescribeKeyResponse describeKeyResponse() {
        return DescribeKeyResponse.builder()
                .keyMetadata(KeyMetadata.builder()
                        .keyId(KEY_ID)
                        .keyUsage(KeyUsageType.SIGN_VERIFY)
                        .keyState(KeyState.ENABLED)
                        .signingAlgorithms(SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256)
                        .build())
                .build();
    }

    private GetPublicKeyResponse getPublicKeyResponse(String keyId) {
        return GetPublicKeyResponse.builder()
                .keyId(keyId)
                .publicKey(SdkBytes.fromByteArray(publicKey.getEncoded()))
                .keyUsage(KeyUsageType.SIGN_VERIFY)
                .signingAlgorithms(SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256)
                .build();
    }

    private KmsException accessDeniedException() {
        KmsException exception = org.mockito.Mockito.mock(KmsException.class);
        when(exception.awsErrorDetails()).thenReturn(
                AwsErrorDetails.builder().errorCode("AccessDeniedException").build());
        return exception;
    }

    private String encode(byte[] bytes) {
        int firstNonZero = 0;
        while (firstNonZero < bytes.length - 1 && bytes[firstNonZero] == 0) {
            firstNonZero++;
        }
        return Base64.getUrlEncoder().withoutPadding()
                .encodeToString(java.util.Arrays.copyOfRange(bytes, firstNonZero, bytes.length));
    }
}
