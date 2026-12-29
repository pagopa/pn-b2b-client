package it.pagopa.pn.interop.cucumber;

import org.junit.platform.suite.api.*;

import static io.cucumber.junit.platform.engine.Constants.*;

@Suite
@IncludeEngines("cucumber")
@SelectClasspathResource("it/pagopa/pn/cucumber")
@ConfigurationParameters({
        @ConfigurationParameter(
                key = PLUGIN_PROPERTY_NAME,
                value = "pretty," +
                        "json:target/cucumber-report-nrt-bff-m2mv2.json," +
                        "html:target/cucumber-report-nrt-bff-m2mv2.html," +
                        "it.pagopa.pn.interop.cucumber.plugins.SetApiProfilePropsPlugin:" +
                        "api.m2m.version=V2;" +
                        "api.mode=RIGHT_FIT;" +
                        "api.set=M2M;" +
                        "api.bff.version=V1"
        ),
        @ConfigurationParameter(key = GLUE_PROPERTY_NAME, value = "it.pagopa.pn.interop.cucumber.steps"),

        // abilita parallelismo JUnit
        @ConfigurationParameter(key = "junit.jupiter.execution.parallel.enabled", value = "true"),
        @ConfigurationParameter(key = "junit.jupiter.execution.parallel.mode.default", value = "concurrent"),

        // Parallelismo Cucumber proporzionale ai processori disponibili alla JVM.
        @ConfigurationParameter(key = PARALLEL_EXECUTION_ENABLED_PROPERTY_NAME, value = "true"),
        @ConfigurationParameter(key = PARALLEL_CONFIG_STRATEGY_PROPERTY_NAME, value = "dynamic"),
        @ConfigurationParameter(key = PARALLEL_CONFIG_DYNAMIC_FACTOR_PROPERTY_NAME, value = "5"),
        // Limita i worker compensativi a due volte il parallelismo desiderato.
        @ConfigurationParameter(key = "cucumber.execution.parallel.config.dynamic.max-pool-size-factor", value = "2"),
        @ConfigurationParameter(key = EXECUTION_MODE_FEATURE_PROPERTY_NAME, value = "concurrent"),

        // serializza gli scenari che eseguono operazioni sulle notifiche
        @ConfigurationParameter(
                key = "cucumber.execution.exclusive-resources.notification-non-concurrent.read-write",
                value = "notification-non-concurrent"
        ),

        @ConfigurationParameter(
                key = "cucumber.execution.parallel.config.dynamic.factor",
                value = "4.0"
        ),
})
@ExcludeTags({"wait_for_fix", "ignore", "adeguamento-analisi-rischio", "certifiedDiscreteAttributeFlagOff", "nuovi-operatori-off", "data-pagination", "m2m-ra-review", "m2m-ra-events"})
@IncludeTags({
        // BFF
        "agreement", "attribute", "descriptor", "document", "eservice", "purpose", "daily_calls_update_request",
        "purpose_latest_risk_analysis", "purpose_risk_analysis", "incaricato", "capofila", "selfcare",
        "app-edit-ff-on", "llgg", "e-service-template", "e-service-template-receive-bff", "purposeTemplate",
        "client_admin", "client", "catalog", "producer", "DPoPSuite", "tenant", "voucher", "dailyCallsThreshold",
        "e-service-async", "e-service-template-async", "voucher_async", "devToolsClientAssertion",
        "manual-archiving-eservice", "notification-manual-archiving-eservice", "certifiedDiscreteAttributeFlagOff",
        "nuovi-operatori","crudNotification", "document-url-description", "document-type-check", "bff-notification",
        "archiviazione-documentale", "delegation-manual-archiving-eservice", "notification-manual-archiving-delegation",
        "producer-keychain", "delegation-duplication",

        // M2M
        "m2m-agreements", "m2m-purposes", "m2m-attributes", "m2m-eservices", "m2m-agreements-parte2-luglio",
        "m2m-parte2-agosto-rilascio1", "m2m-parte2-agosto-rilascio2", "m2m-parte2-settembre",
        "m2m-parte2-ottobre", "m2mEservices", "e-service-template-receive-m2m", "m2m-client", "m2m-purpose-client",
        "m2m-incaricato", "m2m-events", "e-service-template-m2m-version-get", "eservice_published_delegation",
        "producer-keychain-m2m"

})
public class NrtTest {
}
