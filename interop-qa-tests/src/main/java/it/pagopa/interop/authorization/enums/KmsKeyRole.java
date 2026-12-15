package it.pagopa.interop.authorization.enums;

/**
 * Roles mapped to distinct Interop KMS aliases.
 *
 * <p>As of 15/12/2026, M2M and INTERNAL signing changes are infrastructure work and are
 * intentionally deferred pending further verification. M2M tokens are currently issued by
 * the authorization server, while this client does not use INTERNAL tokens.</p>
 */
public enum KmsKeyRole {
    USER("user", "interop-bff-rsa2048"),
    M2M("m2m", "interop-rsa2048"),
    INTERNAL("internal", "interop-internal-rsa2048"),
    MAINTENANCE("maintenance", "interop-maintenance-rsa2048");

    private final String propertySuffix;
    private final String aliasPrefix;

    KmsKeyRole(String propertySuffix, String aliasPrefix) {
        this.propertySuffix = propertySuffix;
        this.aliasPrefix = aliasPrefix;
    }

    /**
     * Returns the property suffix used to configure this role's KMS alias and fallback key ID.
     *
     * @return the lowercase property suffix
     */
    public String getPropertySuffix() {
        return propertySuffix;
    }

    /**
     * Resolves the configured alias, or builds the default environment-specific alias.
     *
     * @param configuredAlias an optional alias override
     * @param environment the Interop environment used by the default alias
     * @return a KMS alias identifier
     */
    public String resolveAlias(String configuredAlias, String environment) {
        String alias = configuredAlias;
        if (alias == null || alias.isBlank()) {
            if (environment == null || environment.isBlank()) {
                throw new IllegalArgumentException("Interop environment is required to resolve the " + this + " KMS alias");
            }
            alias = aliasPrefix + "-" + environment;
        }

        if (alias.startsWith("alias/") || alias.startsWith("arn:")) {
            return alias;
        }
        return "alias/" + alias;
    }
}
