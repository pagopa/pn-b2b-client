package it.pagopa.interop.conf;

import it.pagopa.interop.authorization.enums.KmsKeyRole;
import lombok.Getter;
import lombok.Setter;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Configuration;

@Configuration
@Getter
@Setter
public class InteropClientConfigs {
    @Value("${bff.base-url}")
    private String baseUrl;

    @Value("${m2m.base-url}")
    private String m2mBaseUrl;

    @Value("${m2m.v3.base-url}")
    private String m2mV3BaseUrl;

    @Value("${remote-wellknown-url}")
    private String remoteWellknownUrl;

    @Value("${session.tokens.duration.seconds}")
    private Long sessionTokenDurationSec;

    @Value("${interop-env}")
    private String environment;

    @Value("${max-polling-try-ms}")
    private int maxPollingTry;

    @Value("${max-polling-sleep-ms}")
    private int maxPollingSleep;

    @Value("${interop.kms.alias.user:}")
    private String userKmsAlias;

    @Value("${interop.kms.alias.m2m:}")
    private String m2mKmsAlias;

    @Value("${interop.kms.alias.internal:}")
    private String internalKmsAlias;

    @Value("${interop.kms.alias.maintenance:}")
    private String maintenanceKmsAlias;

    @Value("${interop.kms.kid.user:}")
    private String userKmsKid;

    @Value("${interop.kms.kid.m2m:}")
    private String m2mKmsKid;

    @Value("${interop.kms.kid.internal:}")
    private String internalKmsKid;

    @Value("${interop.kms.kid.maintenance:}")
    private String maintenanceKmsKid;

    /**
     * Returns the configured KMS alias override for a role, if present.
     *
     * @param role KMS role
     * @return configured alias, or an empty string when the role uses its default alias
     */
    public String getKmsAlias(KmsKeyRole role) {
        return switch (role) {
            case USER -> userKmsAlias;
            case M2M -> m2mKmsAlias;
            case INTERNAL -> internalKmsAlias;
            case MAINTENANCE -> maintenanceKmsAlias;
        };
    }

    /**
     * Returns the configured fallback key ID for a role.
     *
     * @param role KMS role
     * @return configured fallback key ID, or an empty string when no fallback is configured
     */
    public String getKmsKid(KmsKeyRole role) {
        return switch (role) {
            case USER -> userKmsKid;
            case M2M -> m2mKmsKid;
            case INTERNAL -> internalKmsKid;
            case MAINTENANCE -> maintenanceKmsKid;
        };
    }
}
