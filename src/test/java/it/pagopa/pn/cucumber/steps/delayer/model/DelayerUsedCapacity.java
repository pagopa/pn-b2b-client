package it.pagopa.pn.cucumber.steps.delayer.model;

import com.fasterxml.jackson.annotation.JsonIgnore;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.databind.JsonNode;
import it.pagopa.pn.cucumber.steps.delayer.utils.DelayerPoolUtils;
import lombok.Getter;
import lombok.Setter;

import java.io.Serializable;

@Getter
@Setter
@JsonIgnoreProperties(ignoreUnknown = true)
public class DelayerUsedCapacity implements Serializable {
    // pk driver~geoKey~products (un record per pool di prodotti)
    private String unifiedDeliveryDriverGeokey;
    // driver~geoKey, chiave della GSI unifiedDeliveryDriverGeoKeyBase-deliveryDate-index
    private String unifiedDeliveryDriverGeoKeyBase;
    private String deliveryDate;
    private String geoKey;
    private String unifiedDeliveryDriver;
    private Integer usedCapacity;
    private Integer capacity;
    private Integer declaredCapacity;
    // Formato (lista o stringa) non ancora definito: normalizzato da getPoolKey()
    private JsonNode products;

    /**
     * Pool di prodotti dell'item in forma canonica (es. "AR,RS").
     */
    @JsonIgnore
    public String getPoolKey() {
        return DelayerPoolUtils.normalizePool(products);
    }
}
