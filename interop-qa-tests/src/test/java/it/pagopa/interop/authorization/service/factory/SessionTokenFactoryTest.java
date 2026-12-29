package it.pagopa.interop.authorization.service.factory;

import com.nimbusds.jwt.SignedJWT;
import com.sun.net.httpserver.HttpServer;
import it.pagopa.interop.authorization.domain.ExternalId;
import it.pagopa.interop.authorization.domain.Tenant;
import it.pagopa.interop.authorization.service.utils.ConfigFileReader;
import it.pagopa.interop.authorization.service.utils.KmsKeyResolver;
import it.pagopa.interop.conf.InteropClientConfigs;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import software.amazon.awssdk.core.SdkBytes;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.DescribeKeyRequest;
import software.amazon.awssdk.services.kms.model.DescribeKeyResponse;
import software.amazon.awssdk.services.kms.model.KeyMetadata;
import software.amazon.awssdk.services.kms.model.KeyUsageType;
import software.amazon.awssdk.services.kms.model.SignRequest;
import software.amazon.awssdk.services.kms.model.SignResponse;
import software.amazon.awssdk.services.kms.model.VerifyRequest;
import software.amazon.awssdk.services.kms.model.VerifyResponse;

import static it.pagopa.interop.authorization.service.utils.KmsKeyResolver.KMS_SIGNING_ALGORITHM;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.verifyNoMoreInteractions;
import static org.mockito.Mockito.when;

class SessionTokenFactoryTest {

    private static final String KEY_ID = "1234abcd-12ab-34cd-56ef-1234567890ab";
    private static final String KEY_ARN = "arn:aws:kms:eu-south-1:111122223333:key/" + KEY_ID;
    private static final SdkBytes SIGNATURE = SdkBytes.fromUtf8String("test-signature");

    private final KmsClient kms = mock(KmsClient.class);
    private final KmsKeyResolver resolver = new KmsKeyResolver(kms);
    private final ConfigFileReader config = mock(ConfigFileReader.class);
    private final InteropClientConfigs interop = new InteropClientConfigs();

    @BeforeEach
    void setUp() {
        interop.setEnvironment("qa");
        interop.setSessionTokenDurationSec(300L);
        var externalId = new ExternalId();
        externalId.setOrigin("test");
        externalId.setValue("test-tenant");
        var tenant = new Tenant();
        tenant.setName("test-tenant");
        tenant.setOrganizationId(Map.of("qa", "test-org-id"));
        tenant.setSelfcareId("test-selfcare-id");
        tenant.setExternalId(externalId);
        tenant.setUserRoles(Map.of("admin", List.of("test-user-id")));
        when(config.getTenantList()).thenReturn(List.of(tenant));
    }

    @Test
    void tracingUsesFirstJwksEntryAndCachesTokensWithoutCallingDescribeKey() throws Exception {
        HttpServer server = startJwksServer("""
                {"keys":[{"kid":"tracing-first","alg":"RS256"},{"kid":"tracing-second","alg":"RS512"}]}
                """);
        try {
            stubSigning();
            var factory = tracingFactory(server);
            var tokens = factory.loadToken();

            assertToken(tokens, "tracing-first", "m2m");
            assertSame(tokens, factory.loadToken());
            assertEquals("dummy", factory.getMaintenanceToken());
            assertKmsKey("tracing-first");
            verifyNoMoreInteractions(kms);
        } finally {
            server.stop(0);
        }
    }

    @Test
    void tracingDoesNotFallBackWhenFirstJwksEntryIsIncomplete() throws Exception {
        HttpServer server = startJwksServer("""
                {"keys":[{"alg":"RS256"},{"kid":"tracing-second","alg":"RS256"}]}
                """);
        try {
            var exception = assertThrows(IllegalArgumentException.class, tracingFactory(server)::loadToken);
            assertTrue(exception.getMessage().contains("missing a valid kid"));
            verifyNoInteractions(kms);
        } finally {
            server.stop(0);
        }
    }

    @Test
    void standardSessionResolvesBffAliasAndSignsWithArn() throws Exception {
        stubSigning();
        var request = DescribeKeyRequest.builder().keyId("alias/interop-bff-rsa2048-qa").build();
        when(kms.describeKey(request)).thenReturn(DescribeKeyResponse.builder()
                .keyMetadata(KeyMetadata.builder()
                        .keyId(KEY_ID)
                        .arn(KEY_ARN)
                        .keyUsage(KeyUsageType.SIGN_VERIFY)
                        .signingAlgorithms(KMS_SIGNING_ALGORITHM)
                        .build())
                .build());

        var factory = new InteropTokenFactory(interop, config, kms, resolver);

        assertToken(factory.loadToken(), KEY_ID, "ui");
        verify(kms).describeKey(request);
        assertKmsKey(KEY_ARN);
        verifyNoMoreInteractions(kms);
    }

    private TracingTokenFactory tracingFactory(HttpServer server) {
        URI uri = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/jwks");
        return new TracingTokenFactory(interop, config, kms, resolver, uri);
    }

    private static HttpServer startJwksServer(String jwks) throws Exception {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        byte[] body = jwks.getBytes(StandardCharsets.UTF_8);
        server.createContext("/jwks", exchange -> {
            try (exchange) {
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
            }
        });
        server.start();
        return server;
    }

    private void stubSigning() {
        when(kms.sign(any(SignRequest.class))).thenReturn(SignResponse.builder().signature(SIGNATURE).build());
        when(kms.verify(any(VerifyRequest.class))).thenReturn(VerifyResponse.builder().signatureValid(true).build());
    }

    private static void assertToken(Map<String, Map<String, List<String>>> tokens, String kid, String audience)
            throws Exception {
        var jwt = SignedJWT.parse(tokens.get("test-tenant").get("admin").get(0));
        assertEquals(kid, jwt.getHeader().getKeyID());
        assertEquals("RS256", jwt.getHeader().getAlgorithm().getName());
        assertEquals(List.of("qa.interop.pagopa.it/" + audience), jwt.getJWTClaimsSet().getAudience());
    }

    private void assertKmsKey(String keyId) {
        var sign = ArgumentCaptor.forClass(SignRequest.class);
        var verification = ArgumentCaptor.forClass(VerifyRequest.class);
        verify(kms).sign(sign.capture());
        verify(kms).verify(verification.capture());
        assertEquals(keyId, sign.getValue().keyId());
        assertEquals(keyId, verification.getValue().keyId());
        assertEquals(KMS_SIGNING_ALGORITHM, sign.getValue().signingAlgorithm());
        assertEquals(KMS_SIGNING_ALGORITHM, verification.getValue().signingAlgorithm());
    }
}
