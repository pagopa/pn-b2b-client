package it.pagopa.pn.client.b2b.pa.mapper.model;

import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.LegalFactCategory;
import it.pagopa.pn.client.b2b.pa.generated.openapi.clients.externalb2bpabundle.model.TimelineElementCategoryV28;
import lombok.Getter;
import lombok.Setter;

@Getter
@Setter
public class PnTimelineLegalFactV28 extends PnTimelineLegalFact {
    protected LegalFactCategory legalFactCategory;
    protected TimelineElementCategoryV28 timelineElementInternalCategory;
}
