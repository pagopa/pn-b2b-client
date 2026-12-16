package it.pagopa.pn.interop.cucumber.steps;

import it.pagopa.pn.interop.cucumber.utility.EServiceNameGenerator;
import io.cucumber.java.Before;
import io.cucumber.java.Scenario;
import io.cucumber.spring.ScenarioScope;
import it.pagopa.interop.authorization.domain.Auth;
import it.pagopa.interop.authorization.domain.Role;
import it.pagopa.interop.authorization.service.identity.IdentityService;
import it.pagopa.interop.authorization.service.utils.PollingService;
import it.pagopa.interop.common.IHttpExecutor;
import it.pagopa.interop.conf.api_profile.ApiProfile;
import it.pagopa.interop.utils.delay_service.DelayService;
import it.pagopa.pn.interop.cucumber.steps.common.*;
import it.pagopa.pn.interop.cucumber.steps.e_service_template.shared.EServiceTemplateStepContext;
import it.pagopa.pn.interop.cucumber.steps.notification.model.NotificationCommonContext;
import it.pagopa.common.model.ISharedContext;
import lombok.Getter;
import lombok.Setter;
import lombok.extern.slf4j.Slf4j;
import org.apache.commons.lang3.RandomStringUtils;
import org.slf4j.MDC;
import org.springframework.beans.factory.annotation.Qualifier;

import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Getter
@Setter
@Slf4j
@ScenarioScope
public class SharedStepsContext implements ISharedContext {
    private final IHttpExecutor httpCallExecutor;
    private final IdentityService identityService;
    private final PollingService pollingService;
    private final DelayService delayService;

    private int testSeed;

    /** Stable alphabetic token for e-service names and their search filters. */
    public String getEServiceNameSeed() {
        return EServiceNameGenerator.seedToken(testSeed);
    }
    private String tenantType;
    private Role role;
    private UUID userId;
    private String userToken;
    private Auth auth;
    private ApiProfile.ApiSet apiSet;
    private ClientCommonContext clientCommonContext;
    private PurposeCommonContext purposeCommonContext;
    private EServicesCommonContext eServicesCommonContext;
    private DelegationCommonContext delegationCommonContext;
    private AttributeCommonContext attributeCommonContext;
    private AgreementCommonContext agreementCommonContext;
    private RiskAnalysisCommonContext riskAnalysisCommonContext;
    private EServiceTemplateStepContext eServiceTemplateStepContext;
    private PurposeTemplateCommonContext purposeTemplateContext;
    private NotificationCommonContext notificationCommonContext = new NotificationCommonContext();
    private ProducerKeychainCommonContext producerKeychainCommonContext;
    private TenantCommonContext tenantCommonContext;
    private AuditTokenContext auditTokenContext;

    public SharedStepsContext(
            IHttpExecutor httpCallExecutor,
            @Qualifier("interopIdentityService") IdentityService identityService,
            PollingService pollingService,
            DelayService delayService) {
        this.httpCallExecutor = httpCallExecutor;
        this.identityService = identityService;
        this.pollingService = pollingService;
        this.delayService = delayService;
    }

    @Before
    public void resetSharedStepsContext() {
        testSeed = ThreadLocalRandom.current().nextInt(0, Integer.MAX_VALUE);
        clientCommonContext = new ClientCommonContext();
        purposeCommonContext = new PurposeCommonContext();
        eServicesCommonContext = new EServicesCommonContext();
        delegationCommonContext = new DelegationCommonContext();
        attributeCommonContext = new AttributeCommonContext();
        agreementCommonContext = new AgreementCommonContext();
        riskAnalysisCommonContext = new RiskAnalysisCommonContext();
        eServiceTemplateStepContext = new EServiceTemplateStepContext();
        purposeTemplateContext = new PurposeTemplateCommonContext();
        producerKeychainCommonContext = new ProducerKeychainCommonContext();
        tenantCommonContext = new TenantCommonContext();
        auditTokenContext = new AuditTokenContext();
    }

    @Before(order = Integer.MIN_VALUE)
    public void configLog(Scenario scenario) {
        MDC.clear();
        MDC.put("scenarioId", extractScenarioId(scenario.getName()));
    }

    private static String extractScenarioId(String scenarioName) {
        String scenarioIdRegex = "^(\\[.+\\])";

        Pattern pattern = Pattern.compile(scenarioIdRegex);
        Matcher matcher = pattern.matcher(scenarioName);

        String scenarioId;
        if (matcher.find()) {
            scenarioId = matcher.group(1);
        } else {
            scenarioId = RandomStringUtils.insecure().nextAlphanumeric(5);
            log.warn(
                "Non è stato possibile estrarre l'ID dello scenario '{}'. "
                    + "Al suo posto verrà utilizzata la stringa '{}'",
                scenarioName,
                scenarioId);
        }

        return scenarioId;
    }

    @Override
    public String getAgreementId() {
        return this.agreementCommonContext.getAgreementId().toString();
    }

    @Override
    public String getEServiceName() {
        return this.eServicesCommonContext.getName();
    }

    @Override
    public String getOldEServiceName() {
        return this.eServicesCommonContext.getOldName();
    }

    @Override
    public String getEServiceId() {
        return this.eServicesCommonContext.getEserviceId().toString();
    }

    @Override
    public String getDescriptorId() {
        return this.eServicesCommonContext.getDescriptorId().toString();
    }

    @Override
    public String getOldDescriptorId() {
        return this.eServicesCommonContext.getOldDescriptorId().toString();
    }

    @Override
    public String getProducerName() {
        return this.eServicesCommonContext.getProducerName();
    }

    @Override
    public String getTemplateProducerName() {
        return this.eServiceTemplateStepContext.getProducerName();
    }

    @Override
    public String getConsumerName() {
        return this.tenantCommonContext.getConsumerTenantName();
    }

    @Override
    public String getPurposeId() {
        // purposeId first or else fallback into newPurposeId
        return (this.purposeCommonContext.getPurposeId() != null) ?
                this.purposeCommonContext.getPurposeId() :
                this.purposeCommonContext.getNewPurposeId().toString();
    }

    @Override
    public String getNewPurposeId() {
        // newPurposeId first or else fallback into purposeId
        return (this.purposeCommonContext.getNewPurposeId() != null) ?
                this.purposeCommonContext.getNewPurposeId().toString() :
                this.purposeCommonContext.getPurposeId();
    }

    @Override
    public String getPurposeTitle() {
        return this.purposeCommonContext.getCreatedPurposes().get(
                this.purposeCommonContext.getCreatedPurposes().size() - 1
        ).getTitle();
    }

    @Override
    public String getEServiceTemplateId() {
        return this.eServiceTemplateStepContext.getLastTemplateManaged().getId().toString();
    }

    @Override
    public String getEServiceTemplateVersionId() {
        return this.eServiceTemplateStepContext.getLastTemplateManaged().getLastVersionId().toString();
    }

    @Override
    public String getEServiceTemplateName() {
        return this.eServiceTemplateStepContext.getLastTemplateManaged().getName();
    }

    @Override
    public String getNewEServiceTemplateName() {
        return this.eServiceTemplateStepContext.getModifiedTemplateName();
    }

    @Override
    public String getDocumentName() {
        return this.eServicesCommonContext.getDocumentName();
    }

    @Override
    public String getAttributeName() {
        return this.attributeCommonContext.getAttributeName();
    }

    @Override
    public String getKeychainId() {
        int lastIndex = this.producerKeychainCommonContext.getProducerKeychainIds().size() - 1;
        return this.producerKeychainCommonContext.getProducerKeychainIds().get(lastIndex).toString();
    }

    @Override
    public String getDeletedKeyId() {
        int lastIndex = this.producerKeychainCommonContext.getDeletedKeyIds().size() - 1;
        return this.producerKeychainCommonContext.getDeletedKeyIds().get(lastIndex);
    }

    @Override
    public String getNewKeyId() {
        return this.clientCommonContext.getNewKeyId();
    }

    @Override
    public String getKeychainName() {
        return this.producerKeychainCommonContext.getKeychainName();
    }


    @Override
    public String getProducerKeyName() {
        return this.producerKeychainCommonContext.getProducerKeyName();
    }


    @Override
    public String getClientId() {
        return this.clientCommonContext.getLastClient().toString();
    }

    @Override
    public String getClientName() {
        int lastIndex = this.clientCommonContext.getClientNames().size() - 1;
        return this.clientCommonContext.getClientNames().get(lastIndex);
    }

    @Override
    public String getDelegationId() {
        return this.delegationCommonContext.getDelegationId().toString();
    }

    @Override
    public String getDelegateName() {
        String tenantAbbreviation = this.delegationCommonContext.getDelegateTenant();
        return identityService.getTenantName(tenantAbbreviation);
    }

    @Override
    public String getCertifierName() {
        return this.attributeCommonContext.getCertifierName();
    }
}
