package it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna;

import io.cucumber.java.en.Then;
import it.pagopa.common.polling.Poller;
import it.pagopa.common.polling.PollingConfig;
import it.pagopa.common.polling.PollingTimeoutException;
import it.pagopa.pn.client.b2b.pa.domain.DataVaultRecipientAddresses;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.internalb2bpainformal.model.InformalTimelineElementV1;
import it.pagopa.pn.client.b2b.pa.service.impl.PnExternalServiceClientImpl;
import it.pagopa.pn.cucumber.steps.SharedSteps;
import it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model.ComparableAddress;
import it.pagopa.pn.cucumber.steps.pa.PresaInCaricoNoticaBonariaSteps;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.config.ConfigurableBeanFactory;
import org.springframework.context.annotation.Scope;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Base64;
import java.util.List;
import java.util.Optional;
import java.util.function.Predicate;

import static org.assertj.core.api.Assertions.assertThat;

@Scope(value = ConfigurableBeanFactory.SCOPE_PROTOTYPE)
@RequiredArgsConstructor
public class CampaignPhysicalAddressVerificationSteps {

    private static final String REGISTRIES_RESPONSE = "PUBLIC_REGISTRY_VALIDATION_RESPONSE";
    private static final String ANALOG_SEND = "SEND_ANALOG_MESSAGE";
    private static final PollingConfig ANALOG_SEND_POLLING = PollingConfig.of(Duration.ofMinutes(17), Duration.ofSeconds(15));

    private final SharedSteps sharedSteps;
    private final PresaInCaricoNoticaBonariaSteps informalNotificationSteps;
    private final PnExternalServiceClientImpl externalServiceClient;

    @Then("la notifica bonaria è spedita all'indirizzo indicato dall'ente")
    public void sentToSenderAddress() {
        checkShippingAddress(senderAddress());
    }

    @Then("la notifica bonaria è spedita all'indirizzo restituito dai registri nazionali")
    public void sentToRegistriesAddress() {
        checkShippingAddress(registriesAddress());
    }

    @Then("su data-vault l'indirizzo della notifica bonaria è quello indicato dall'ente")
    public void dataVaultHasSenderAddress() {
        checkDataVault(senderAddress());
    }

    @Then("su data-vault l'indirizzo della notifica bonaria è quello restituito dai registri nazionali")
    public void dataVaultHasRegistriesAddress() {
        checkDataVault(registriesAddress());
    }

    /**
     * Se i due indirizzi coincidono la sostituzione non si può osservare: lo scenario deve fallire.
     */
    @Then("su data-vault l'indirizzo indicato dall'ente è stato sostituito da quello restituito dai registri nazionali")
    public void dataVaultSenderAddressReplaced() {
        ComparableAddress registries = registriesAddress();
        assertThat(registries)
                .as("L'indirizzo dei registri nazionali deve essere diverso da quello indicato dall'ente")
                .isNotEqualTo(senderAddress());
        checkDataVault(registries);
    }

    private void checkShippingAddress(ComparableAddress expected) {
        Predicate<Optional<ComparableAddress>> present = Optional::isPresent;
        try {
            ComparableAddress actual = Poller.pollUntil(() -> timelineAddress(ANALOG_SEND), present, ANALOG_SEND_POLLING).orElseThrow();
            assertThat(actual).as("Indirizzo di spedizione della notifica bonaria %s", iun()).isEqualTo(expected);
        } catch (PollingTimeoutException e) {
            throw new AssertionError("La notifica bonaria %s non è stata spedita".formatted(iun()), e);
        }
    }

    /**
     * Data-vault conserva l'indirizzo originale e quello normalizzato: devono riportare entrambi quello atteso.
     */
    private void checkDataVault(ComparableAddress expected) {
        assertThat(dataVaultAddress(false))
                .as("Indirizzo originale su data-vault della notifica bonaria %s", iun())
                .isEqualTo(expected);
        assertThat(dataVaultAddress(null))
                .as("Indirizzo effettivo su data-vault della notifica bonaria %s", iun())
                .isEqualTo(expected);
    }

    private ComparableAddress dataVaultAddress(Boolean normalized) {
        List<DataVaultRecipientAddresses> recipients = externalServiceClient.getNotificationAddresses(iun(), normalized);
        assertThat(recipients).as("Destinatari su data-vault della notifica bonaria %s", iun()).hasSize(1);
        return ComparableAddress.of(recipients.get(0).physicalAddress());
    }

    private ComparableAddress senderAddress() {
        ComparableAddress address = ComparableAddress.of(
                informalNotificationSteps.getInformalCommunication().getRecipients().get(0).getPhysicalAddress());
        assertThat(address).as("L'ente deve aver indicato un indirizzo fisico").isNotNull();
        return address;
    }

    private ComparableAddress registriesAddress() {
        return timelineAddress(REGISTRIES_RESPONSE).orElseThrow(() -> new AssertionError(
                "I registri nazionali non hanno restituito un indirizzo per la notifica bonaria " + iun()));
    }

    private Optional<ComparableAddress> timelineAddress(String category) {
        return sharedSteps.getSentInformalSentNotificationLastVersion().getTimeline().stream()
                .filter(element -> element.getCategory() != null && category.equals(element.getCategory().getValue()))
                .map(InformalTimelineElementV1::getDetails)
                .filter(details -> details != null && details.getPhysicalAddress() != null)
                .map(details -> ComparableAddress.of(details.getPhysicalAddress()))
                .findFirst();
    }

    /**
     * Una richiesta rifiutata non riporta lo IUN: l'id della richiesta è lo IUN in base64.
     */
    private String iun() {
        return new String(Base64.getDecoder().decode(informalNotificationSteps.getSavedNotificationRequestId()), StandardCharsets.UTF_8);
    }
}
