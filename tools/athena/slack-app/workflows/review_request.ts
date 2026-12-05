import { DefineWorkflow, Schema } from "deno-slack-sdk/mod.ts";
import { StartReview } from "../functions/start_review.ts";

const ReviewRequest = DefineWorkflow({
  callback_id: "athena_review_request",
  title: "Athena — Review PST",
  description: "Richiedi la review di un PST tramite GitHub",
  input_parameters: {
    properties: {
      interactivity: { type: Schema.slack.types.interactivity },
      channel_id: { type: Schema.slack.types.channel_id },
    },
    required: ["interactivity", "channel_id"],
  },
});

const form = ReviewRequest.addStep(Schema.slack.functions.OpenForm, {
  title: "Athena — Review PST",
  interactivity: ReviewRequest.inputs.interactivity,
  submit_label: "Conferma",
  fields: {
    elements: [{
      name: "qa_epic",
      title: "QA Epic",
      description: "Inserisci la chiave Jira, ad esempio QA-19843",
      type: Schema.types.string,
    }],
    required: ["qa_epic"],
  },
});

const request = ReviewRequest.addStep(StartReview, {
  qa_epic: form.outputs.fields.qa_epic,
});

ReviewRequest.addStep(Schema.slack.functions.SendEphemeralMessage, {
  channel_id: ReviewRequest.inputs.channel_id,
  user_id: ReviewRequest.inputs.interactivity.interactor.id,
  message: request.outputs.message,
});

export default ReviewRequest;
