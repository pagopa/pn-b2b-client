package it.pagopa.interop.authorization.service.factory;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import it.pagopa.interop.authorization.service.utils.ConfigFileReader;
import it.pagopa.interop.authorization.service.utils.KmsKeyResolver;
import it.pagopa.interop.conf.InteropClientConfigs;
import lombok.Getter;
import lombok.Setter;
import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.SigningAlgorithmSpec;

import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.util.List;
import java.util.Map;

@Slf4j
@Getter
@Setter
public class TracingTokenFactory extends SessionTokenFactory {

    private static final URI DEFAULT_WELL_KNOWN_URI = URI.create(
            "https://tracing-qa-only-well-known-qa.s3.eu-south-1.amazonaws.com/.well-known/jwks.json");
    private static final int JWKS_TIMEOUT_MILLIS = 10_000;
    private final URI wellKnownUri;
    private Map<String, Map<String, List<String>>> cachedTokens = null;

    public TracingTokenFactory(
        InteropClientConfigs interopClientConfigs,
        ConfigFileReader configFileReader,
        KmsClient kmsClient,
        KmsKeyResolver kmsKeyResolver
    ) {
        this(interopClientConfigs, configFileReader, kmsClient, kmsKeyResolver, DEFAULT_WELL_KNOWN_URI);
    }

    TracingTokenFactory(InteropClientConfigs interopClientConfigs, ConfigFileReader configFileReader,
                        KmsClient kmsClient, KmsKeyResolver kmsKeyResolver, URI wellKnownUri) {
        super(interopClientConfigs, configFileReader, kmsClient, kmsKeyResolver);
        this.wellKnownUri = wellKnownUri;
    }

    @Override
    public Map<String, Map<String, List<String>>> loadToken() {
        try {
            if (cachedTokens == null) cachedTokens = generateSessionToken();
        } catch (Exception ex) {
            throw new IllegalArgumentException("There was an error while creating the session token: " + ex.getMessage(), ex);
        }
        return cachedTokens;
    }

    @Override
    protected String sessionAudience() {
        return "{{ENVIRONMENT}}.interop.pagopa.it/m2m";
    }

    @Override
    protected SigningKey resolveSessionSigningKey() throws IOException {
        HttpURLConnection connection = (HttpURLConnection) wellKnownUri.toURL().openConnection();
        connection.setConnectTimeout(JWKS_TIMEOUT_MILLIS);
        connection.setReadTimeout(JWKS_TIMEOUT_MILLIS);
        try {
            int status = connection.getResponseCode();
            if (status != HttpURLConnection.HTTP_OK) {
                throw new IOException("Unable to fetch tracing JWKS: HTTP " + status);
            }
            try (InputStream input = connection.getInputStream()) {
                JsonNode jwks = new ObjectMapper().readTree(input);
                JsonNode keys = jwks == null ? null : jwks.path("keys");
                if (keys == null || !keys.isArray() || keys.isEmpty()) {
                    throw new IOException("Tracing JWKS contains no keys");
                }
                JsonNode firstKey = keys.get(0);
                String kid = requiredText(firstKey, "kid");
                String alg = requiredText(firstKey, "alg");
                return new SigningKey(kid, kid, alg, SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256);
            }
        } finally {
            connection.disconnect();
        }
    }

    private static String requiredText(JsonNode key, String field) throws IOException {
        JsonNode value = key.path(field);
        if (!value.isTextual() || value.textValue().isBlank()) {
            throw new IOException("First tracing JWKS key is missing a valid " + field);
        }
        return value.textValue();
    }

    @Override
    public String getMaintenanceToken() throws Exception {
        return "dummy";
    }
}
