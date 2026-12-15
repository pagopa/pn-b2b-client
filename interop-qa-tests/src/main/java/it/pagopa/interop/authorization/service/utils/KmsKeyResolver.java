package it.pagopa.interop.authorization.service.utils;

import it.pagopa.interop.authorization.enums.KmsKeyRole;
import java.math.BigInteger;
import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.X509EncodedKeySpec;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.DescribeKeyRequest;
import software.amazon.awssdk.services.kms.model.DescribeKeyResponse;
import software.amazon.awssdk.services.kms.model.GetPublicKeyRequest;
import software.amazon.awssdk.services.kms.model.GetPublicKeyResponse;
import software.amazon.awssdk.services.kms.model.KeyState;
import software.amazon.awssdk.services.kms.model.KeyUsageType;
import software.amazon.awssdk.services.kms.model.KmsException;
import software.amazon.awssdk.services.kms.model.SigningAlgorithmSpec;

/**
 * Resolves role-specific KMS aliases and verifies their public keys against the remote JWKS.
 */
@Slf4j
public class KmsKeyResolver {
    public static final SigningAlgorithmSpec KMS_SIGNING_ALGORITHM =
            SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256;
    private static final String JWT_SIGNING_ALGORITHM = "RS256";
    private static final String ACCESS_DENIED = "AccessDeniedException";

    private final KmsClient kmsClient;
    private final ConcurrentMap<String, KeyMaterial> keyMaterialCache = new ConcurrentHashMap<>();

    /**
     * Creates a resolver backed by the supplied AWS KMS client.
     *
     * @param kmsClient AWS KMS client
     */
    public KmsKeyResolver(KmsClient kmsClient) {
        this.kmsClient = kmsClient;
    }

    /**
     * Resolves an alias to the matching well-known key and verifies its public material.
     *
     * @param role role whose alias is being resolved
     * @param environment Interop environment
     * @param configuredAlias optional alias override
     * @param fallbackKid optional key ID to use when DescribeKey is denied
     * @param wellKnownKeys keys published by the remote JWKS
     * @return the validated signing key details for JWT construction and KMS calls
     */
    public ResolvedKey resolve(
            KmsKeyRole role,
            String environment,
            String configuredAlias,
            String fallbackKid,
            Map<String, WellKnownKey> wellKnownKeys
    ) {
        String alias = role.resolveAlias(configuredAlias, environment);
        if (wellKnownKeys == null || wellKnownKeys.isEmpty()) {
            throw new IllegalStateException("The remote JWKS contains no signing keys for KMS alias " + alias);
        }

        KeyMaterial keyMaterial = keyMaterialCache.computeIfAbsent(alias, this::loadKeyMaterial);
        String kid = keyMaterial.keyId();
        if (kid == null || kid.isBlank()) {
            if (fallbackKid == null || fallbackKid.isBlank()) {
                throw new IllegalStateException("Cannot resolve the KMS key ID for role " + role + " and alias " + alias
                        + ": kms:DescribeKey was denied and no fallback key ID is configured. "
                        + "Set interop.kms.kid." + role.getPropertySuffix() + ".");
            }
            kid = fallbackKid;
            log.warn("Using configured KMS key ID fallback for role {} and alias {}; kms:DescribeKey was denied",
                    role, alias);
        }

        WellKnownKey wellKnownKey = wellKnownKeys.get(kid);
        if (wellKnownKey == null) {
            throw new IllegalStateException("KMS key ID " + kid + " resolved for role " + role + " and alias " + alias
                    + " is not published by the remote JWKS");
        }
        if (!JWT_SIGNING_ALGORITHM.equals(wellKnownKey.alg())) {
            throw new IllegalStateException("Unsupported JWT signing algorithm " + wellKnownKey.alg()
                    + " for role " + role + " and KMS key ID " + kid);
        }
        verifyPublicKeyMatchesJwks(alias, kid, keyMaterial.publicKey(), wellKnownKey);
        return new ResolvedKey(alias, kid, wellKnownKey.alg(), KMS_SIGNING_ALGORITHM);
    }

    private KeyMaterial loadKeyMaterial(String alias) {
        String keyId = describeKey(alias);
        GetPublicKeyResponse publicKeyResponse;
        try {
            publicKeyResponse = kmsClient.getPublicKey(GetPublicKeyRequest.builder().keyId(alias).build());
        } catch (KmsException exception) {
            throw new IllegalStateException("Unable to retrieve the public key for KMS alias " + alias
                    + " using kms:GetPublicKey", exception);
        }
        if (publicKeyResponse == null || publicKeyResponse.publicKey() == null) {
            throw new IllegalStateException("KMS returned no public key for alias " + alias);
        }
        if (publicKeyResponse.keyUsage() != KeyUsageType.SIGN_VERIFY) {
            throw new IllegalStateException("KMS alias " + alias + " is not configured for signing and verification");
        }
        List<SigningAlgorithmSpec> publicKeyAlgorithms = publicKeyResponse.signingAlgorithms();
        if (publicKeyAlgorithms == null || !publicKeyAlgorithms.contains(KMS_SIGNING_ALGORITHM)) {
            throw new IllegalStateException("KMS alias " + alias + " does not support " + KMS_SIGNING_ALGORITHM);
        }
        if (publicKeyResponse.keyId() == null || publicKeyResponse.keyId().isBlank()) {
            throw new IllegalStateException("KMS returned no key ID with the public key for alias " + alias);
        }
        if (keyId != null && !keyId.equals(publicKeyResponse.keyId())) {
            throw new IllegalStateException("DescribeKey and GetPublicKey resolved different KMS keys for alias " + alias);
        }

        try {
            var publicKey = KeyFactory.getInstance("RSA")
                    .generatePublic(new X509EncodedKeySpec(publicKeyResponse.publicKey().asByteArray()));
            if (!(publicKey instanceof RSAPublicKey rsaPublicKey)) {
                throw new IllegalStateException("KMS alias " + alias + " does not resolve to an RSA public key");
            }
            return new KeyMaterial(keyId, rsaPublicKey);
        } catch (GeneralSecurityException exception) {
            throw new IllegalStateException("Unable to parse the RSA public key returned for KMS alias " + alias, exception);
        }
    }

    private String describeKey(String alias) {
        DescribeKeyResponse response;
        try {
            response = kmsClient.describeKey(DescribeKeyRequest.builder().keyId(alias).build());
        } catch (KmsException exception) {
            if (isAccessDenied(exception)) {
                return null;
            }
            throw new IllegalStateException("Unable to resolve KMS alias " + alias + " using kms:DescribeKey"
                    + errorCodeSuffix(exception), exception);
        }

        if (response == null || response.keyMetadata() == null) {
            throw new IllegalStateException("KMS returned no key metadata for alias " + alias);
        }
        var metadata = response.keyMetadata();
        if (metadata.keyUsage() != KeyUsageType.SIGN_VERIFY) {
            throw new IllegalStateException("KMS alias " + alias + " is not configured for signing and verification");
        }
        if (metadata.keyState() != KeyState.ENABLED) {
            throw new IllegalStateException("KMS alias " + alias + " points to a key that is not enabled");
        }
        List<SigningAlgorithmSpec> algorithms = metadata.signingAlgorithms();
        if (algorithms == null || !algorithms.contains(KMS_SIGNING_ALGORITHM)) {
            throw new IllegalStateException("KMS alias " + alias + " does not support "
                    + KMS_SIGNING_ALGORITHM);
        }
        if (metadata.keyId() == null || metadata.keyId().isBlank()) {
            throw new IllegalStateException("KMS returned no key ID for alias " + alias);
        }
        return metadata.keyId();
    }

    private void verifyPublicKeyMatchesJwks(
            String alias,
            String kid,
            RSAPublicKey publicKey,
            WellKnownKey wellKnownKey
    ) {
        try {
            BigInteger modulus = new BigInteger(1, Base64.getUrlDecoder().decode(wellKnownKey.n()));
            BigInteger exponent = new BigInteger(1, Base64.getUrlDecoder().decode(wellKnownKey.e()));
            if (!publicKey.getModulus().equals(modulus) || !publicKey.getPublicExponent().equals(exponent)) {
                throw new IllegalStateException("The public key returned by KMS alias " + alias
                        + " does not match JWKS key ID " + kid);
            }
        } catch (IllegalArgumentException exception) {
            throw new IllegalStateException("The JWKS key ID " + kid + " has invalid RSA public key parameters", exception);
        }
    }

    private boolean isAccessDenied(KmsException exception) {
        return exception.awsErrorDetails() != null
                && ACCESS_DENIED.equals(exception.awsErrorDetails().errorCode());
    }

    private String errorCodeSuffix(KmsException exception) {
        if (exception.awsErrorDetails() == null || exception.awsErrorDetails().errorCode() == null) {
            return "";
        }
        return " (" + exception.awsErrorDetails().errorCode() + ")";
    }

    /**
     * A public RSA key entry from the remote JWKS.
     *
     * @param kid key identifier
     * @param alg JWT signing algorithm
     * @param n Base64URL-encoded RSA modulus
     * @param e Base64URL-encoded RSA public exponent
     */
    public record WellKnownKey(String kid, String alg, String n, String e) {}

    /**
     * A resolved and validated KMS signing key.
     *
     * @param alias KMS alias used for signing and verification
     * @param kid key ID published in the JWT header
     * @param jwtAlgorithm JWT algorithm published in the header
     * @param kmsAlgorithm KMS signing algorithm
     */
    public record ResolvedKey(
            String alias,
            String kid,
            String jwtAlgorithm,
            SigningAlgorithmSpec kmsAlgorithm
    ) {}

    private record KeyMaterial(String keyId, RSAPublicKey publicKey) {}
}
