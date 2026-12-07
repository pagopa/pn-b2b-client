import { Manifest } from "deno-slack-sdk/mod.ts";
import ReviewRequest from "./workflows/review_request.ts";

export default Manifest({
  name: "Athena",
  description: "Richieste di review dei PST",
  icon: "assets/icon.png",
  workflows: [ReviewRequest],
  outgoingDomains: ["api.github.com"],
  botScopes: ["commands", "chat:write"],
});
