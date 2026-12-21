package it.pagopa.pn.cucumber;

import org.junit.platform.suite.api.*;

import static io.cucumber.junit.platform.engine.Constants.*;

/**
 * Capacità di recapito per pool di prodotti (DelayerCapacityPool.feature), con Step Function.
 */
@Suite
@IncludeEngines("cucumber")
@SelectClasspathResource("it/pagopa/pn/cucumber")
@ConfigurationParameter(key = PLUGIN_PROPERTY_NAME, value = "pretty")
@ConfigurationParameter(
        key = PLUGIN_PROPERTY_NAME,
        value = "json:target/cucumber-report.json,html:target/cucumber-report.html"
)
@ConfigurationParameter(
        key = GLUE_PROPERTY_NAME,
        value = "it.pagopa.pn.cucumber.steps"
)
// Imposta esecuzione sequenziale: gli scenari puliscono le stesse tabelle target e avviano ciascuno la propria
// BatchWorkflowStateMachine sulla stessa settimana di pianificazione
@ConfigurationParameter(
        key = EXECUTION_MODE_FEATURE_PROPERTY_NAME,
        value = "same_thread"
)
@ExcludeTags({"ignore"})
@IncludeTags({"delayerPool"})
public class DelayerCapacityPoolTest {
}
