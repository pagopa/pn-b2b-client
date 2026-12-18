package it.pagopa.interop.authorization.enums;

/**
 * Roles mapped to distinct Interop KMS aliases.
 *
 * <p>As of 15/12/2026, M2M and INTERNAL signing changes are infrastructure work and are
 * intentionally deferred pending further verification. M2M tokens are currently issued by
 * the authorization server, while this client does not use INTERNAL tokens.</p>
 */
public enum KmsKeyRole {
    BFF("interop-bff-rsa2048"),
    M2M("interop-rsa2048"),
    INTERNAL("interop-internal-rsa2048"),
    MAINTENANCE("interop-maintenance-rsa2048");

    private final String aliasPrefix;

    KmsKeyRole(String aliasPrefix) {
        this.aliasPrefix = aliasPrefix;
    }

    /**
     * Builds the environment-specific alias for this role.
     *
     * @param environment the Interop environment
     * @return a KMS alias identifier
     */
    public String resolveAlias(String environment) {
        if (environment == null || environment.isBlank()) {
            throw new IllegalArgumentException("Interop environment is required to resolve the " + this + " KMS alias");
        }
        return "alias/" + aliasPrefix + "-" + environment;
    }
}
