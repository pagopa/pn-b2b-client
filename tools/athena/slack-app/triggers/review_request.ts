import { Trigger } from "deno-slack-api/types.ts";
import { TriggerContextData, TriggerTypes } from "deno-slack-api/mod.ts";
import ReviewRequest from "../workflows/review_request.ts";

const trigger: Trigger<typeof ReviewRequest.definition> = {
  type: TriggerTypes.Shortcut,
  name: "Athena — Review PST",
  description: "Apri il modulo di richiesta review PST",
  workflow: "#/workflows/athena_review_request",
  inputs: {
    interactivity: { value: TriggerContextData.Shortcut.interactivity },
    channel_id: { value: TriggerContextData.Shortcut.channel_id },
  },
};

export default trigger;
