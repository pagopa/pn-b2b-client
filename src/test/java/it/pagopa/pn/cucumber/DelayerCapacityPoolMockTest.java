package it.pagopa.pn.cucumber;

import org.junit.platform.suite.api.*;

import static io.cucumber.junit.platform.engine.Constants.*;

/**
 * Capacità mock per pool di prodotti (DelayerCapacityPoolMock.feature).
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
// Imposta esecuzione sequenziale: ogni scenario elimina e ricrea le stesse tabelle mock nel Background
@ConfigurationParameter(
        key = EXECUTION_MODE_FEATURE_PROPERTY_NAME,
        value = "same_thread"
)
@ExcludeTags({"ignore"})
@IncludeTags({"delayerPoolMock"})
public class DelayerCapacityPoolMockTest {
}
