package it.pagopa.interop.authorization.service.utils;

import it.pagopa.interop.authorization.enums.KmsKeyRole;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import software.amazon.awssdk.services.kms.KmsClient;
import software.amazon.awssdk.services.kms.model.DescribeKeyRequest;
import software.amazon.awssdk.services.kms.model.DescribeKeyResponse;
import software.amazon.awssdk.services.kms.model.KeyUsageType;
import software.amazon.awssdk.services.kms.model.KmsException;
import software.amazon.awssdk.services.kms.model.SigningAlgorithmSpec;

/**
 * Resolves role-specific KMS aliases to concrete keys for JWT signing and verification.
 */
public class KmsKeyResolver {
    public static final SigningAlgorithmSpec KMS_SIGNING_ALGORITHM =
            SigningAlgorithmSpec.RSASSA_PKCS1_V1_5_SHA_256;
    private static final String JWT_SIGNING_ALGORITHM = "RS256";

    private final KmsClient kmsClient;
    private final ConcurrentMap<String, ResolvedKey> signingKeyCache = new ConcurrentHashMap<>();

    /**
     * Creates a resolver backed by the supplied AWS KMS client.
     *
     * @param kmsClient AWS KMS client
     */
    public KmsKeyResolver(KmsClient kmsClient) {
        this.kmsClient = kmsClient;
    }

    /**
     * Resolves an alias to the KMS key and the key ID to put in the JWT header.
     *
     * @param role role whose alias is being resolved
     * @param environment Interop environment
     * @return signing key details for JWT construction and KMS calls
     */
    public ResolvedKey resolve(KmsKeyRole role, String environment) {
        String alias = role.resolveAlias(environment);
        return signingKeyCache.computeIfAbsent(alias, this::describeKey);
    }

    private ResolvedKey describeKey(String alias) {
        DescribeKeyResponse response;
        try {
            response = kmsClient.describeKey(DescribeKeyRequest.builder().keyId(alias).build());
        } catch (KmsException exception) {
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
        List<SigningAlgorithmSpec> algorithms = metadata.signingAlgorithms();
        if (algorithms == null || !algorithms.contains(KMS_SIGNING_ALGORITHM)) {
            throw new IllegalStateException("KMS alias " + alias + " does not support "
                    + KMS_SIGNING_ALGORITHM);
        }
        if (metadata.keyId() == null || metadata.keyId().isBlank()) {
            throw new IllegalStateException("KMS returned no key ID for alias " + alias);
        }
        if (metadata.arn() == null || metadata.arn().isBlank()) {
            throw new IllegalStateException("KMS returned no key ARN for alias " + alias);
        }
        return new ResolvedKey(alias, metadata.arn(), metadata.keyId(),
                JWT_SIGNING_ALGORITHM, KMS_SIGNING_ALGORITHM);
    }

    private String errorCodeSuffix(KmsException exception) {
        if (exception.awsErrorDetails() == null || exception.awsErrorDetails().errorCode() == null) {
            return "";
        }
        return " (" + exception.awsErrorDetails().errorCode() + ")";
    }

    /**
     * A resolved KMS signing key.
     *
     * @param alias KMS alias resolved for this role
     * @param kmsKeyId resolved KMS key ARN
     * @param kid key ID published in the JWT header
     * @param jwtAlgorithm JWT algorithm published in the header
     * @param kmsAlgorithm KMS signing algorithm
     */
    public record ResolvedKey(
            String alias,
            String kmsKeyId,
            String kid,
            String jwtAlgorithm,
            SigningAlgorithmSpec kmsAlgorithm
    ) {}

}
