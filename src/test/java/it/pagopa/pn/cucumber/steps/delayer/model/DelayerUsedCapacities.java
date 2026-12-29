package it.pagopa.pn.cucumber.steps.delayer.model;

/**
 * Risposta di GET_USED_CAPACITY: sempre {@code { items: [...] }}, un item per pool di prodotti
 * ({@code { items: [] }} se non esiste capacità usata).
 */
public class DelayerUsedCapacities extends DelayerItems<DelayerUsedCapacity> {
}
