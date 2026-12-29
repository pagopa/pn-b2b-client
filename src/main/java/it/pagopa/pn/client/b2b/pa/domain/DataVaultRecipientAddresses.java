package it.pagopa.pn.client.b2b.pa.domain;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

@JsonIgnoreProperties(ignoreUnknown = true)
public record DataVaultRecipientAddresses(PhysicalAddress physicalAddress) {

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record PhysicalAddress(String address, String cap, String municipality, String province) {
    }
}
