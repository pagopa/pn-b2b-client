package it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna;

import io.cucumber.java.en.Given;
import it.pagopa.pn.cucumber.steps.ingestionPagamenti.PaymentEventsSetupSteps;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.config.ConfigurableBeanFactory;
import org.springframework.context.annotation.Scope;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Le campagne non vengono create: gli step verificano che la configurazione sia quella attesa dallo scenario.
 */
@Scope(value = ConfigurableBeanFactory.SCOPE_PROTOTYPE)
@RequiredArgsConstructor
public class CampaignPhysicalAddressSetupSteps {

    // Nomi dell'analisi, da confermare quando la configurazione viene salvata su pn-Campaigns
    private static final String SEARCH_CONFIGURATION = "physicalAddressSearchConfiguration";
    private static final String SEARCH_MODE = "mode";
    private static final String ONLY_SENDER = "ONLY_SENDER";
    private static final String SENDER_REGISTRIES = "SENDER_REGISTRIES";
    private static final String REGISTRIES_SENDER = "REGISTRIES_SENDER";

    private static final String WORKFLOW = "workflow";
    private static final String CHANNEL = "channel";
    private static final String ANALOG = "ANALOG";

    private final PaymentEventsSetupSteps campaignSteps;

    @Given("la campagna {string} del {string} cerca l'indirizzo fisico solo tra quelli dell'ente")
    public void campaignSearchesOnlySender(String campaignId, String paName) {
        checkSearchMode(campaignId, paName, ONLY_SENDER);
    }

    @Given("la campagna {string} del {string} cerca l'indirizzo fisico prima tra quelli dell'ente, poi nei registri nazionali")
    public void campaignSearchesSenderThenRegistries(String campaignId, String paName) {
        checkSearchMode(campaignId, paName, SENDER_REGISTRIES);
    }

    @Given("la campagna {string} del {string} cerca l'indirizzo fisico prima nei registri nazionali, poi tra quelli dell'ente")
    public void campaignSearchesRegistriesThenSender(String campaignId, String paName) {
        checkSearchMode(campaignId, paName, REGISTRIES_SENDER);
    }

    @Given("la campagna {string} del {string} non specifica dove cercare l'indirizzo fisico")
    public void campaignWithoutSearchConfiguration(String campaignId, String paName) {
        assertThat(campaignSteps.campaignItem(campaignId, paName))
                .as("La campagna %s non deve avere l'attributo %s", campaignId, SEARCH_CONFIGURATION)
                .doesNotContainKey(SEARCH_CONFIGURATION);
    }

    @Given("la campagna {string} del {string} prevede solo l'invio digitale")
    public void campaignIsDigitalOnly(String campaignId, String paName) {
        AttributeValue workflow = campaignSteps.campaignItem(campaignId, paName).get(WORKFLOW);
        assertThat(workflow).as("Workflow della campagna %s", campaignId).isNotNull();
        List<String> channels = workflow.l().stream().map(step -> step.m().get(CHANNEL).s()).toList();
        assertThat(channels)
                .as("Canali della campagna %s", campaignId)
                .isNotEmpty()
                .doesNotContain(ANALOG);
    }

    private void checkSearchMode(String campaignId, String paName, String expectedMode) {
        AttributeValue configuration = campaignSteps.campaignItem(campaignId, paName).get(SEARCH_CONFIGURATION);
        assertThat(configuration)
                .as("La campagna %s deve avere l'attributo %s", campaignId, SEARCH_CONFIGURATION)
                .isNotNull();
        assertThat(configuration.m().get(SEARCH_MODE))
                .as("%s.%s della campagna %s", SEARCH_CONFIGURATION, SEARCH_MODE, campaignId)
                .isEqualTo(AttributeValue.fromS(expectedMode));
    }
}
