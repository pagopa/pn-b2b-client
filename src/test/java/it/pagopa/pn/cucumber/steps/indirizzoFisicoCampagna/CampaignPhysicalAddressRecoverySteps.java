package it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna;

import io.cucumber.java.en.Then;
import it.pagopa.pn.cucumber.steps.fatturazioneComBo.service.InternalTimelineService;
import it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model.AddressRecovery;
import it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model.AddressSource;
import it.pagopa.pn.cucumber.steps.pa.PresaInCaricoNoticaBonariaSteps;
import it.pagopa.pn.cucumber.steps.tracciaturaIndagine.reader.TimelineDetailsReader;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.config.ConfigurableBeanFactory;
import org.springframework.context.annotation.Scope;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

import static it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model.AddressSource.REGISTRIES;
import static it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model.AddressSource.SENDER;
import static org.assertj.core.api.Assertions.assertThat;

/**
 * I tentativi si leggono dalla timeline interna: non è detto che lo scarto di un indirizzo sia esposto all'ente.
 */
@Scope(value = ConfigurableBeanFactory.SCOPE_PROTOTYPE)
@RequiredArgsConstructor
public class CampaignPhysicalAddressRecoverySteps {

    // Nome dell'analisi, da confermare quando la funzionalità arriva in DEV
    private static final String REGISTRIES_ERROR = "error";

    private final PresaInCaricoNoticaBonariaSteps informalNotificationSteps;
    private final InternalTimelineService internalTimelineService;
    private final TimelineDetailsReader timelineDetailsReader;

    private final List<AddressSource> verifiedSources = new ArrayList<>();

    @Then("non c'è nessun tentativo di recupero dell'indirizzo fisico")
    public void noAttempts() {
        AddressRecovery recovery = recovery();
        assertThat(recovery.attemptedSources()).as("Fonti provate in %s", recovery).isEmpty();
        assertThat(recovery.usedAddresses()).as("Indirizzi usati in %s", recovery).isZero();
    }

    /**
     * Le fonti provate devono essere quelle già verificate dallo scenario, nello stesso ordine.
     */
    @Then("non ci sono altri tentativi di recupero dell'indirizzo fisico")
    public void noOtherAttempts() {
        assertThat(verifiedSources).as("Lo scenario deve prima verificare almeno un tentativo").isNotEmpty();
        AddressRecovery recovery = recovery();
        assertThat(recovery.attemptedSources()).as("Fonti provate in %s", recovery).isEqualTo(verifiedSources);
    }

    @Then("l'indirizzo fisico indicato dall'ente viene usato")
    public void senderAddressUsed() {
        checkUsed(recovery(), SENDER);
    }

    @Then("l'indirizzo fisico indicato dall'ente viene scartato perché non postalizzabile")
    public void senderAddressDiscarded() {
        checkDiscarded(recovery(), SENDER);
    }

    @Then("i registri nazionali vengono interrogati e il loro indirizzo fisico viene usato")
    public void registriesAddressUsed() {
        AddressRecovery recovery = recovery();
        checkRegistriesCalled(recovery);
        checkUsed(recovery, REGISTRIES);
    }

    @Then("i registri nazionali vengono interrogati e il loro indirizzo fisico viene scartato perché non postalizzabile")
    public void registriesAddressDiscarded() {
        AddressRecovery recovery = recovery();
        checkRegistriesCalled(recovery);
        checkDiscarded(recovery, REGISTRIES);
    }

    /**
     * La risposta senza indirizzo può mancare dalla timeline: conta che non ci sia un errore.
     */
    @Then("i registri nazionali vengono interrogati ma non hanno un indirizzo fisico")
    public void registriesWithoutAddress() {
        AddressRecovery recovery = recovery();
        checkRegistriesCalled(recovery);
        assertThat(registriesErrors()).as("Errori dei registri nazionali in %s", recovery).isEmpty();
        checkNoRegistriesAddress(recovery);
    }

    @Then("i registri nazionali vengono interrogati ma rispondono con un errore")
    public void registriesInError() {
        AddressRecovery recovery = recovery();
        checkRegistriesCalled(recovery);
        assertThat(registriesErrors()).as("Errori dei registri nazionali in %s", recovery).isNotEmpty();
        checkNoRegistriesAddress(recovery);
    }

    private void checkUsed(AddressRecovery recovery, AddressSource source) {
        assertThat(recovery.checked(source)).as("Indirizzo della fonte %s controllato in %s", source, recovery).isTrue();
        assertThat(recovery.discarded(source)).as("Indirizzo della fonte %s scartato in %s", source, recovery).isFalse();
        assertThat(recovery.usedAddresses()).as("Indirizzi usati in %s", recovery).isEqualTo(1);
        verifiedSources.add(source);
    }

    private void checkDiscarded(AddressRecovery recovery, AddressSource source) {
        assertThat(recovery.checked(source)).as("Indirizzo della fonte %s controllato in %s", source, recovery).isTrue();
        assertThat(recovery.discarded(source)).as("Indirizzo della fonte %s scartato in %s", source, recovery).isTrue();
        verifiedSources.add(source);
    }

    private void checkRegistriesCalled(AddressRecovery recovery) {
        assertThat(recovery.registriesCalled()).as("Registri nazionali interrogati in %s", recovery).isTrue();
    }

    private void checkNoRegistriesAddress(AddressRecovery recovery) {
        assertThat(recovery.checked(REGISTRIES)).as("Indirizzo dei registri nazionali controllato in %s", recovery).isFalse();
        verifiedSources.add(REGISTRIES);
    }

    private List<String> registriesErrors() {
        return timelineDetailsReader.readDetails(iun(), AddressRecovery.REGISTRIES_RESPONSE, 0, null).stream()
                .map(details -> details.get(REGISTRIES_ERROR))
                .filter(Objects::nonNull)
                .filter(error -> !error.isBlank())
                .toList();
    }

    private AddressRecovery recovery() {
        AddressRecovery recovery = new AddressRecovery(internalTimelineService.timeline(iun()));
        assertThat(recovery.timeline()).as("Timeline interna della notifica bonaria %s", iun()).isNotEmpty();
        return recovery;
    }

    private String iun() {
        return informalNotificationSteps.iunFromRequestId();
    }
}
