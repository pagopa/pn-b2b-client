package it.pagopa.pn.cucumber;


import org.junit.platform.suite.api.*;

import static io.cucumber.junit.platform.engine.Constants.*;

@Suite
@IncludeEngines("cucumber")
@SelectClasspathResource("it/pagopa/pn/cucumber")
@ConfigurationParameter(key = PLUGIN_PROPERTY_NAME, value = "pretty")
@ConfigurationParameter(key = PLUGIN_PROPERTY_NAME, value = "json:target/cucumber-report.json," +
        "html:target/cucumber-report.html")
@ConfigurationParameter(key = GLUE_PROPERTY_NAME, value = "it.pagopa.pn.cucumber.steps")
@ConfigurationParameter(key = EXECUTION_MODE_FEATURE_PROPERTY_NAME, value = "concurrent")
@ExcludeTags({
        // già esclusi in precedenza
        "ignore", "uat", "integration", "realNR", "mockNormalizzatore", "giacenza890Complex", "raddAlternativeCsv", "rasterScartoCON996",
        // scenari che invocano servizi reali (non mock): non eseguibili in ambiente di test
        "realExtrnalChannel", "realNormalizzatore", "realPec",
        // scenari pensati esclusivamente per l'ambiente UAT
        "uatCM", "uatEnvCondition", "validazioneDeduplicaUAT", "informalUAT", "failPecUat",
        "AdeguamentoIndirizzoANPR_Full_UAT", "AdeguamentoIndirizzoANPR_Minimal_UAT", "AdeguamentoIndirizzoANPR_Old_UAT",
        "OnlyEnvTest",
        // webhook: esclusi temporaneamente per il primo tentativo di parallelizzazione massima
        "webhook1", "webhook2", "webhook3", "webhook4",
        "webhookV23", "webhookV24", "webhookV25", "webhookV26", "webhookV27", "webhookV28", "webhookV29", "webhookV30", "webhookV30Informal",
        "webhookHeader", "oldWebhookTest",
        // delayer: setup/cleanup globale dedicato (DelayerParallelSuiteHooks) incompatibile con una suite generica
        "delayer1", "delayer2", "delayer3", "delayer4", "delayer5", "delayer6", "delayer7", "delayer9",
        "delayer10", "delayer11", "delayer12", "delayer13", "delayer14", "delayer15", "delayer16",
        "delayerMockTables", "delayerSkipSenderLimitFlagOn", "delayerSkipSenderLimitFlagOff"
})
public class NrtTest_test {
}
