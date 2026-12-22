package it.pagopa.pn.cucumber.steps.indirizzoFisicoCampagna.model;

import it.pagopa.pn.client.b2b.pa.domain.DataVaultRecipientAddresses;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.internalb2bpainformal.model.PhysicalAddress;
import it.pagopa.pn.cucumber.steps.informalNotification.domain.model.InformalPhysicalAddress;

import java.util.Locale;

/**
 * Indirizzo ridotto ai campi che lo identificano, senza differenze di maiuscole e spazi: il normalizzatore le modifica.
 */
public record ComparableAddress(String address, String zip, String municipality, String province) {

    public ComparableAddress {
        address = clean(address);
        zip = clean(zip);
        municipality = clean(municipality);
        province = clean(province);
    }

    public static ComparableAddress of(InformalPhysicalAddress source) {
        return source == null ? null
                : new ComparableAddress(source.getAddress(), source.getZip(), source.getMunicipality(), source.getProvince());
    }

    public static ComparableAddress of(PhysicalAddress source) {
        return source == null ? null
                : new ComparableAddress(source.getAddress(), source.getZip(), source.getMunicipality(), source.getProvince());
    }

    public static ComparableAddress of(DataVaultRecipientAddresses.PhysicalAddress source) {
        return source == null ? null
                : new ComparableAddress(source.address(), source.cap(), source.municipality(), source.province());
    }

    private static String clean(String value) {
        return value == null ? "" : value.strip().replaceAll("\\s+", " ").toUpperCase(Locale.ITALIAN);
    }
}
