package it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum AddressSource {
    SENDER("SPECIAL"),
    REGISTRIES("GENERAL");

    private final String timelineCode;
}
