package it.pagopa.pn.cucumber.utils;


import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.TimelineElementV28;
import it.pagopa.pn.cucumber.utils.datatestVersions.AbstractDataTest;
import lombok.Data;

/**
 * TODO: Al momento la tengo perché è usata anche in altri punti fuori da AvanzamentoNotificheB2BSteps ma poi diventerà superflua
 */
@Data
public class DataTest extends AbstractDataTest {

    private TimelineElementV28 timelineElement;
}