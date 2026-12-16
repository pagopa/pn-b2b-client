package it.pagopa.pn.interop.cucumber.steps.m2m.eservice.assistant;

import it.pagopa.pn.interop.cucumber.utility.EServiceNameGenerator;
import io.cucumber.spring.ScenarioScope;
import it.pagopa.interop.eservice.service.IM2MEserviceClient.EServiceNamePatchRequest;
import it.pagopa.interop.generated.openapi.clients.m2mGateway.model.EService;
import it.pagopa.pn.interop.cucumber.steps.ClientTokenConfigurator;
import it.pagopa.pn.interop.cucumber.steps.SharedStepsContext;
import it.pagopa.pn.interop.cucumber.steps.m2m.eservice.mapper.EServiceNameMapper;
import lombok.EqualsAndHashCode;
import lombok.ToString;
import org.springframework.stereotype.Component;

import java.util.UUID;

@ToString
@EqualsAndHashCode(callSuper = true)
@Component
@ScenarioScope
public class EServiceNamePatchOperationsAssistant extends EServiceGenericPatchOperationsAssistant<EServiceNamePatchRequest> {
    public EServiceNamePatchOperationsAssistant(
        EServiceNameMapper resourceMapper,
        SharedStepsContext sharedStepsContext,
        ClientTokenConfigurator tokenConfigurator,
        EServicePatchContext patchContext
    ) {
        super(resourceMapper, sharedStepsContext, tokenConfigurator.getM2meServiceClient(), patchContext, tokenConfigurator);
    }

    @Override
    protected EServiceNamePatchRequest buildDefaultPatchRequest() {
        return EServiceNamePatchRequest.builder()
            .name("patched name - " + EServiceNameGenerator.randomLetters(5))
            .build();
    }

    @Override
    protected EService patchResource(UUID uuid, EServiceNamePatchRequest patchRequest) {
        return this.client.patchEServiceName(uuid, patchRequest);
    }

}