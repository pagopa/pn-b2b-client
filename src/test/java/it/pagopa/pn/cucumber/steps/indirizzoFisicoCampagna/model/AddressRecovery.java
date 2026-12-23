package it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model;

import it.pagopa.pn.cucumber.steps.fatturazioneComBo.model.InternalTimelineElement;

import java.util.Arrays;
import java.util.List;
import java.util.Optional;

/**
 * Tentativi di recupero dell'indirizzo fisico, ricavati dalla timeline interna in ordine cronologico.
 */
public record AddressRecovery(List<InternalTimelineElement> timeline) {

    public static final String REGISTRIES_RESPONSE = "PUBLIC_REGISTRY_VALIDATION_RESPONSE";

    private static final String REGISTRIES_CALL = "PUBLIC_REGISTRY_VALIDATION_CALL";
    private static final String NORMALIZATION_REQUEST = "VALIDATE_NORMALIZE_ADDRESSES_REQUEST";
    private static final String NORMALIZED = "NORMALIZED_ADDRESS";

    // Nomi dell'analisi, da confermare quando la funzionalità arriva in DEV
    private static final String NORMALIZATION_FAILURE = "NORMALIZE_ADDRESS_FAILURE";
    private static final String SOURCE_IN_ID = ".SOURCE_";

    /** Fonti provate, nell'ordine in cui sono state provate. */
    public List<AddressSource> attemptedSources() {
        return timeline.stream().map(this::sourceOf).flatMap(Optional::stream).distinct().toList();
    }

    public boolean registriesCalled() {
        return !elements(REGISTRIES_CALL).isEmpty();
    }

    public boolean checked(AddressSource source) {
        return has(NORMALIZATION_REQUEST, source);
    }

    public boolean discarded(AddressSource source) {
        return has(NORMALIZATION_FAILURE, source);
    }

    public int usedAddresses() {
        return elements(NORMALIZED).size();
    }

    /** Id degli elementi, da riportare nei messaggi di errore. */
    @Override
    public String toString() {
        return timeline.stream().map(InternalTimelineElement::timelineElementId).toList().toString();
    }

    private boolean has(String category, AddressSource source) {
        return elements(category).stream().map(this::sourceOf).flatMap(Optional::stream).anyMatch(source::equals);
    }

    private List<InternalTimelineElement> elements(String category) {
        return timeline.stream().filter(element -> category.equals(element.category())).toList();
    }

    private Optional<AddressSource> sourceOf(InternalTimelineElement element) {
        return switch (element.category()) {
            case REGISTRIES_CALL, REGISTRIES_RESPONSE -> Optional.of(AddressSource.REGISTRIES);
            case NORMALIZATION_REQUEST, NORMALIZATION_FAILURE -> Optional.of(sourceInId(element.timelineElementId()));
            default -> Optional.empty();
        };
    }

    private static AddressSource sourceInId(String timelineElementId) {
        return Arrays.stream(AddressSource.values())
                .filter(source -> timelineElementId.contains(SOURCE_IN_ID + source.getTimelineCode()))
                .findFirst()
                .orElseThrow(() -> new AssertionError("L'elemento di timeline %s non riporta la fonte dell'indirizzo".formatted(timelineElementId)));
    }
}
