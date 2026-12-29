package it.pagopa.pn.cucumber.steps.delayer.model;

import com.fasterxml.jackson.annotation.JsonIgnore;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import it.pagopa.pn.cucumber.steps.delayer.utils.DelayerPoolUtils;
import lombok.Getter;
import lombok.Setter;

import java.io.Serializable;
import java.util.List;

@Getter
@Setter
@JsonIgnoreProperties(ignoreUnknown = true)
public class DelayerDeclaredCapacityItem implements Serializable {
    // pk normalizzata per pool (tenderId~driver~geoKey), senza il segmento prodotto del record su DynamoDB
    private String pk;
    private String unifiedDeliveryDriverGeokey;
    private String deliveryDate;
    private String geoKey;
    private String unifiedDeliveryDriver;
    private Integer usedCapacity;
    private Integer capacity;
    private Integer peakCapacity;

    // Campi non documentati nel readme
    private List<String> products;

    /**
     * Pool di prodotti dell'item in forma canonica (es. "AR,RS").
     */
    @JsonIgnore
    public String getPoolKey() {
        return DelayerPoolUtils.normalizePool(products);
    }
}
