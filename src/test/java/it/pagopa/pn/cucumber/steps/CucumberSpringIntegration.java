package it.pagopa.pn.cucumber.steps;

import io.cucumber.spring.CucumberContextConfiguration;
import it.pagopa.common.config.AwsConfig;
import it.pagopa.common.util.CloudWatchLogsService;
import it.pagopa.pn.client.b2b.audit.AuditLogPrivateApiClient;
import it.pagopa.pn.cucumber.steps.config.SendHttpCallExecutorConfiguration;
import it.pagopa.pn.client.b2b.generated.openapi.clients.generate.api.externalregistry.selfcare.privateapi.AooUoIdsApi;
import it.pagopa.pn.client.b2b.pa.cache.CacheConfig;
import it.pagopa.pn.client.b2b.pa.config.PnB2bClientTimingConfigs;
import it.pagopa.pn.client.b2b.pa.config.TemplateEngineConfigBean;
import it.pagopa.pn.client.b2b.pa.config.springconfig.*;
import it.pagopa.pn.client.b2b.pa.mapper.NotificationSearchParamMapper;
import it.pagopa.pn.client.b2b.pa.parsing.config.PnLegalFactTokenProperty;
import it.pagopa.pn.client.b2b.pa.parsing.config.PnLegalFactTokens;
import it.pagopa.pn.client.b2b.pa.parsing.parser.impl.PnParser;
import it.pagopa.pn.client.b2b.pa.parsing.service.impl.PnParserService;
import it.pagopa.pn.client.b2b.pa.polling.design.PnPollingFactory;
import it.pagopa.pn.client.b2b.pa.polling.impl.PnPollingServicePaymentInfo;
import it.pagopa.pn.client.b2b.pa.polling.impl.v1.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v20.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v21.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v23.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v24.PnPollingServiceWebhookV24;
import it.pagopa.pn.client.b2b.pa.polling.impl.v25.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v26.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v27.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v28.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v29.*;
import it.pagopa.pn.client.b2b.pa.polling.impl.v30.*;
import it.pagopa.pn.client.b2b.pa.provider.DestinatarioRegistry;
import it.pagopa.pn.client.b2b.pa.provider.SenderInfoProvider;
import it.pagopa.pn.client.b2b.pa.service.DynamoDbService;
import it.pagopa.pn.client.b2b.pa.service.SqsService;
import it.pagopa.pn.client.b2b.pa.service.IBffMandateServiceApi;
import it.pagopa.pn.client.b2b.pa.service.IMandateReverseServiceClient;
import it.pagopa.pn.client.b2b.pa.service.impl.*;
import it.pagopa.pn.client.b2b.pa.service.utils.InteropTokenInjector;
import it.pagopa.pn.client.b2b.pa.service.utils.InteropTokenSingleton;
import it.pagopa.pn.client.b2b.pa.service.utils.SettableAuthTokenRaddCognito;
import it.pagopa.pn.client.b2b.pa.utils.DataPreparationRaddVpceService;
import it.pagopa.pn.client.b2b.pa.utils.TimingForPolling;
import it.pagopa.pn.cucumber.steps.censimentoStimeMittenti.model.StimeMittentiContext;
import it.pagopa.pn.cucumber.steps.delayer.client.DelayerLambdaClient;
import it.pagopa.pn.cucumber.steps.delayer.client.PortfatControlLambdaClient;
import it.pagopa.pn.cucumber.steps.delayer.client.PortfatLambdaClient;
import it.pagopa.pn.cucumber.steps.delayer.loader.DelayerCsvLoader;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerContext;
import it.pagopa.pn.cucumber.steps.delayer.model.DelayerSuiteContext;
import it.pagopa.pn.cucumber.steps.delayer.planner.DelayerPlanner;
import it.pagopa.pn.cucumber.steps.delayer.service.DelayerMockService;
import it.pagopa.pn.cucumber.steps.delayer.service.DelayerSevice;
import it.pagopa.pn.cucumber.steps.delayer.service.DelayerSkipSenderLimitService;
import it.pagopa.pn.cucumber.steps.esitiNationalRegistry.service.NationalRegistryBatchService;
import it.pagopa.pn.cucumber.steps.esitiNationalRegistry.service.NationalRegistryRequestService;
import it.pagopa.pn.cucumber.steps.pa.service.PtEntiDelegantiService;
import it.pagopa.pn.cucumber.steps.delayer.utils.DelayerPaperDeliveryUtils;
import it.pagopa.pn.cucumber.steps.delayer.validator.DelayerValidator;
import it.pagopa.pn.cucumber.steps.informalNotification.adapter.InformalCommunicationAdapterResolver;
import it.pagopa.pn.cucumber.steps.informalNotification.adapter.v1.InformalCommunicationV1Adapter;
import it.pagopa.pn.cucumber.steps.externalChannel.builders.PaperEngageRequestBuilder;
import it.pagopa.pn.cucumber.steps.pa.builders.DowntimeEventBuilder;
import it.pagopa.pn.cucumber.steps.informalNotification.builders.InformalRecipientBuilder;
import it.pagopa.pn.cucumber.steps.informalNotification.mapper.InformalNotificationRequestMapper;
import it.pagopa.pn.cucumber.steps.informalNotification.provider.InformalMessageProvider;
import it.pagopa.pn.cucumber.steps.informalNotification.utils.NotificationInformalUtilsV1;
import it.pagopa.pn.cucumber.steps.pa.service.DocumentTagsService;
import it.pagopa.pn.cucumber.steps.pa.service.TransformedDocumentService;
import it.pagopa.pn.cucumber.steps.ioMock.context.IoMockScenarioContext;
import it.pagopa.pn.cucumber.steps.ioMock.context.IoMockScenarioContext;
import it.pagopa.pn.cucumber.steps.paperTracker.parser.EventTimelineParser;
import it.pagopa.pn.cucumber.steps.paperTracker.proxy.PaperTrackerSchemaValidatorProxy;
import it.pagopa.pn.cucumber.steps.recipient.OtpCodeService;
import it.pagopa.pn.cucumber.steps.templateEngine.TemplateConfiguration;
import it.pagopa.pn.cucumber.steps.tracciaturaIndagine.reader.TimelineDetailsReader;
import it.pagopa.pn.cucumber.steps.templateEngine.context.TemplateEngineContextFactory;
import it.pagopa.pn.cucumber.steps.templateEngine.service.HtmlEscapeService;
import it.pagopa.pn.cucumber.steps.utilitySteps.CieGeneratorTool;
import it.pagopa.pn.cucumber.steps.fatturazioneComBo.context.NotificheBonarieFatturazioneScenarioContext;
import it.pagopa.pn.cucumber.steps.fatturazioneComBo.service.InternalTimelineService;
import it.pagopa.pn.cucumber.steps.fatturazioneComBo.service.InvoicingRecordService;
import it.pagopa.pn.cucumber.steps.fatturazioneComBo.service.NotificationCostExpectations;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.config.PaymentEventsSettings;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.context.PaymentEventsScenarioContext;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.service.PagoPaPaymentEventService;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.service.PaymentErrorQueueService;
import it.pagopa.pn.cucumber.steps.messaggiCortesiaEmail.service.TestEmailInboxService;
import it.pagopa.pn.cucumber.utils.LambdaInvoker;
import it.pagopa.pn.cucumber.utils.notificationsearch.NotificationSearchCriteriaMapper;
import it.pagopa.pn.cucumber.utils.notificationsearch.OldNotificationSearchService;
import it.pagopa.pn.cucumber.utils.validator.SchemaValidator;
import org.springframework.boot.autoconfigure.jackson.JacksonAutoConfiguration;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.scheduling.annotation.EnableScheduling;

@CucumberContextConfiguration
@SpringBootTest(classes = {
        SendHttpCallExecutorConfiguration.class,
        JacksonAutoConfiguration.class,
        ApiKeysConfiguration.class,
        BearerTokenConfiguration.class,
        TimingConfiguration.class,
        RestTemplateConfiguration.class,
        AwsConfig.class,
        PnPaB2bExternalClientImpl.class,
        PnWebRecipientExternalClientImpl.class,
        PnWebhookB2bExternalClientImpl.class,
        PnWebMandateExternalClientImpl.class,
        B2bMandateServiceClientImpl.class,
        MandateInternalClientImpl.class,
        MandateB2BExternalClientImpl.class,
        PnExternalServiceClientImpl.class,
        PnWebUserAttributesInternalClientImpl.class,
        PnAppIOB2bExternalClientImpl.class,
        PnApiKeyManagerExternalClientImpl.class,
        PnDowntimeLogsExternalClientImpl.class,
        PnIoUserAttributerExternaClient.class,
        PnPaperTrackerClientImpl.class,
        PnBffPaClientImpl.class,
        PnPrivateDeliveryPushExternalClient.class,
        InteropTokenSingleton.class,
        InteropTokenInjector.class,
        PnServiceDeskClientImpl.class,
        PnGPDClientImpl.class,
        PnPaymentInfoClientImpl.class,
        PnRaddFsuClientImpl.class,
        PnRaddAlternativeClientImpl.class,
        PnRaddAlternativeV2ClientImpl.class,
        PnRaddCapCoverageClientImpl.class,
        PnCfgClientImpl.class,
        TimingForPolling.class,
        PnB2bClientTimingConfigs.class,
        PnIOConnectorClientImpl.class,
        PnPollingFactory.class,
        PnPollingServicePaymentInfo.class,
        CieGeneratorTool.class,
        TaxIdConfiguration.class,
        TestEmailConfig.class,

        PnPollingServiceTimelineRapidV1.class,
        PnPollingServiceStatusRapidV1.class,
        PnPollingServiceTimelineSlowV1.class,
        PnPollingServiceStatusSlowV1.class,
        PnPollingServiceValidationStatusV1.class,

        PnPollingServiceTimelineRapidV20.class,
        PnPollingServiceStatusRapidV20.class,
        PnPollingServiceTimelineSlowV20.class,
        PnPollingServiceStatusSlowV20.class,
        PnPollingServiceValidationStatusV20.class,
        PnPollingServiceWebhookV20.class,

        PnPollingServiceTimelineRapidV21.class,
        PnPollingServiceStatusRapidV21.class,
        PnPollingServiceTimelineSlowV21.class,
        PnPollingServiceStatusSlowV21.class,
        PnPollingServiceValidationStatusV21.class,

        PnPollingServiceTimelineRapidV23.class,
        PnPollingServiceStatusRapidV23.class,
        PnPollingServiceTimelineSlowV23.class,
        PnPollingServiceTimelineSlowE2eV23.class,
        PnPollingServiceStatusSlowV23.class,
        PnPollingServiceValidationStatusV23.class,
        PnPollingServiceValidationStatusNoAcceptedV23.class,
        PnPollingServiceValidationStatusAcceptedShortV23.class,
        PnPollingServiceWebhookV23.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV23.class,
        PnPollingServiceStatusExtraRapidV23.class,
        PnPollingServiceTimelineExtraRapidV23.class,

        PnPollingServiceWebhookV24.class,

        PnPollingServiceTimelineRapidV25.class,
        PnPollingServiceStatusRapidV25.class,
        PnPollingServiceTimelineSlowV25.class,
        PnPollingServiceTimelineSlowE2eV25.class,
        PnPollingServiceStatusSlowV25.class,
        PnPollingServiceValidationStatusV25.class,
        PnPollingServiceValidationStatusNoAcceptedV25.class,
        PnPollingServiceValidationStatusAcceptedShortV25.class,
        PnPollingServiceWebhookV25.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV25.class,
        PnPollingServiceStatusExtraRapidV25.class,
        PnPollingServiceTimelineExtraRapidV25.class,

        PnPollingServiceTimelineRapidV26.class,
        PnPollingServiceStatusRapidV26.class,
        PnPollingServiceTimelineSlowV26.class,
        PnPollingServiceTimelineSlowE2eV26.class,
        PnPollingServiceStatusSlowV26.class,
        PnPollingServiceValidationStatusV26.class,
        PnPollingServiceValidationStatusNoAcceptedV26.class,
        PnPollingServiceValidationStatusAcceptedShortV26.class,
        PnPollingServiceWebhookV26.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV26.class,
        PnPollingServiceStatusExtraRapidV26.class,
        PnPollingServiceTimelineExtraRapidV26.class,

        PnPollingServiceTimelineRapidV27.class,
        PnPollingServiceStatusRapidV27.class,
        PnPollingServiceTimelineSlowV27.class,
        PnPollingServiceTimelineSlowE2eV27.class,
        PnPollingServiceStatusSlowV27.class,
        PnPollingServiceValidationStatusV27.class,
        PnPollingServiceValidationStatusNoAcceptedV27.class,
        PnPollingServiceValidationStatusAcceptedShortV27.class,
        PnPollingServiceWebhookV27.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV27.class,
        PnPollingServiceStatusExtraRapidV27.class,
        PnPollingServiceTimelineExtraRapidV27.class,

        PnPollingServiceTimelineRapidV28.class,
        PnPollingServiceStatusRapidV28.class,
        PnPollingServiceTimelineSlowV28.class,
        PnPollingServiceTimelineSlowE2eV28.class,
        PnPollingServiceStatusSlowV28.class,
        PnPollingServiceValidationStatusV28.class,
        PnPollingServiceValidationStatusNoAcceptedV28.class,
        PnPollingServiceValidationStatusAcceptedShortV28.class,
        PnPollingServiceWebhookV28.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV28.class,
        PnPollingServiceStatusExtraRapidV28.class,
        PnPollingServiceTimelineExtraRapidV28.class,

        PnPollingServiceTimelineRapidV29.class,
        PnPollingServiceStatusRapidV29.class,
        PnPollingServiceTimelineSlowV29.class,
        PnPollingServiceTimelineSlowE2eV29.class,
        PnPollingServiceStatusSlowV29.class,
        PnPollingServiceValidationStatusV29.class,
        PnPollingServiceValidationStatusNoAcceptedV29.class,
        PnPollingServiceValidationStatusAcceptedShortV29.class,
        PnPollingServiceWebhookV29.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV29.class,
        PnPollingServiceStatusExtraRapidV29.class,
        PnPollingServiceTimelineExtraRapidV29.class,

        PnPollingServiceTimelineRapidV30.class,
        PnPollingServiceStatusRapidV30.class,
        PnPollingServiceTimelineSlowV30.class,
        PnPollingServiceTimelineSlowE2eV30.class,
        PnPollingServiceStatusSlowV30.class,
        PnPollingServiceValidationStatusV30.class,
        PnPollingServiceValidationStatusNoAcceptedV30.class,
        PnPollingServiceValidationStatusAcceptedShortV30.class,
        PnPollingServiceWebhookV30.class,
        PnPollingServiceValidationStatusAcceptedExtraRapidV30.class,
        PnPollingServiceStatusExtraRapidV30.class,
        PnPollingServiceTimelineExtraRapidV30.class,

        PortfatLambdaClient.class,
        MailSenderConfig.class,
        PnParserService.class,
        LegalFactTokenConfiguration.class,
        PnLegalFactTokenProperty.class,
        PnLegalFactTokens.class,
        PnParser.class,
        PnExternalChannelsServiceClientImpl.class,
        PnSafeStoragePrivateClientImpl.class,
        PnBFFRecipientNotificationClientImpl.class,
        IPnInteropProbingClientImpl.class,
        PaperCalculatorClientImpl.class,
        PnExternalRegistryPrivateUserApiImpl.class,
        IMandateReverseServiceClient.class,
        MandateReverseServiceClientImpl.class,
        B2BRecipientExternalClientImpl.class,
        RecipientInternalClientImpl.class,
        RecipientB2BExternalClientImpl.class,
        IBffMandateServiceApi.class,
        BffMandateServiceClientImpl.class,
        B2BDeliveryPushServiceClientImpl.class,
        B2BUserAttributesExternalClientImpl.class,
        IPnLegalPersonAuthClientImpl.class,
        IPnLegalPersonVirtualKeyServiceClientImpl.class,
        IPnTosPrivacyClientImpl.class,
        TemplateEngineClientImpl.class,
        PnPaperChannelClientImpl.class,
        TemplateConfiguration.class,
        TemplateEngineContextFactory.class,
        HtmlEscapeService.class,
        EmdIntegrationApiImpl.class,
        SettableAuthTokenRaddCognito.class,
        EventTimelineParser.class,
        PnMandateAppIoClientImpl.class,
        ReworkTimelineClientImpl.class,
        PnPaB2bInternalInformalClientImpl.class,
        CloudWatchLogsService.class,
        AuditLogPrivateApiClient.class,
        LambdaInvoker.class,
        TemplateEngineConfigBean.class,
        SchemaValidator.class,
        PaperTrackerSchemaValidatorProxy.class,
        DelayerLambdaClient.class,
        DelayerSevice.class,
        DelayerMockService.class,
        DelayerValidator.class,
        DelayerContext.class,
        DelayerSuiteContext.class,
        DelayerPaperDeliveryUtils.class,
        DelayerCsvLoader.class,
        DelayerPlanner.class,
        PnExternalChannelsInternalClientImpl.class,
        PaperEngageRequestBuilder.class,
        DowntimeEventBuilder.class,
        PnEcInternalClientImpl.class,
        DynamoDbService.class,
        SqsService.class,
        TimelineDetailsReader.class,
        AwsConfig.class,
        SenderInfoProvider.class,
        DestinatarioRegistry.class,
        CacheConfig.class,
        AooUoIdsClientImpl.class,
        AooUoIdsApi.class,
        PnPtInstitutionsClientImpl.class,
        PnSelfcareDelegationsClientImpl.class,
        PtEntiDelegantiService.class,
        OtpCodeService.class,
        InformalRecipientBuilder.class,
        InformalNotificationRequestMapper.class,
        InformalMessageProvider.class,
        PnRaddVpceAdapter.class,
        PnRaddNetVpceClientImpl.class,
        DataPreparationRaddVpceService.class,
        PnNotificationCostClientImpl.class,
        NotificationInformalUtilsV1.class,
        PnPaB2bExternalInformalClientImpl.class,
        StimeMittentiContext.class,
        NotificationSearchParamMapper.class,
        NotificationSearchCriteriaMapper.class,
        B2BSenderReadClientImpl.class,
        NotificationInformalUtilsV1.class,
        DelayerSkipSenderLimitService.class,
        TransformedDocumentService.class,
        DocumentTagsService.class,
        PortfatControlLambdaClient.class,
        InformalCommunicationV1Adapter.class,
        InformalCommunicationAdapterResolver.class,
        IoMockScenarioContext.class,
        IoMockScenarioContext.class,
        DocumentTagsService.class,
        NotificheBonarieFatturazioneScenarioContext.class,
        InternalTimelineService.class,
        InvoicingRecordService.class,
        NotificationCostExpectations.class,
        PnKafkaMockClientImpl.class,
        PaymentEventsScenarioContext.class,
        PagoPaPaymentEventService.class,
        PaymentErrorQueueService.class,
        TestEmailInboxService.class,
        PaymentEventsSettings.class,
        NationalRegistryBatchService.class,
        OldNotificationSearchService.class,
        NationalRegistryRequestService.class
})
@EnableScheduling
@EnableConfigurationProperties
public class CucumberSpringIntegration {
}
