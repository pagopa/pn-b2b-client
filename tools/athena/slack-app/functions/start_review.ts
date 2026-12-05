import { DefineFunction, Schema, SlackFunction } from "deno-slack-sdk/mod.ts";

export const StartReview = DefineFunction({
  callback_id: "athena_start_review",
  title: "Avvia review Athena",
  description: "Avvia la GitHub Action per la QA Epic",
  source_file: "functions/start_review.ts",
  input_parameters: {
    properties: {
      qa_epic: { type: Schema.types.string },
    },
    required: ["qa_epic"],
  },
  output_parameters: {
    properties: { message: { type: Schema.types.string } },
    required: ["message"],
  },
});

export default SlackFunction(StartReview, async ({ inputs, env }) => {
  const epic = inputs.qa_epic.trim().toUpperCase();
  if (!/^QA-[1-9][0-9]*$/.test(epic)) {
    return {
      outputs: {
        message: "QA Epic non valida. Inserisci una chiave come QA-19843.",
      },
    };
  }
  const token = env.GITHUB_DISPATCH_TOKEN;
  const ref = env.ATHENA_GITHUB_REF;
  if (!token || !ref) {
    return {
      outputs: {
        message:
          "Avvio non disponibile. Configurare GITHUB_DISPATCH_TOKEN e ATHENA_GITHUB_REF nell’App Athena.",
      },
    };
  }
  const repository = env.ATHENA_GITHUB_REPOSITORY || "pagopa/pn-b2b-client";
  if (!/^[\w.-]+\/[\w.-]+$/.test(repository)) {
    return {
      outputs: { message: "Configurazione repository GitHub non valida." },
    };
  }
  const workflow = "athena-review-pst.yml";
  try {
    const response = await fetch(
      `https://api.github.com/repos/${repository}/actions/workflows/${workflow}/dispatches`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "application/vnd.github+json",
          "X-GitHub-Api-Version": "2022-11-28",
        },
        body: JSON.stringify({
          ref,
          inputs: { qa_epic: epic, model: env.ATHENA_MODEL || "auto" },
        }),
        signal: AbortSignal.timeout(15000),
      },
    );
    if (!response.ok) {
      return {
        outputs: {
          message:
            `Avvio di ${epic} rifiutato da GitHub (HTTP ${response.status}). Verificare token, branch e disponibilità del workflow.`,
        },
      };
    }
    return {
      outputs: {
        message:
          `GitHub ha accettato la richiesta di review per ${epic}. Segui l’esecuzione su https://github.com/${repository}/actions/workflows/${workflow}`,
      },
    };
  } catch {
    return {
      outputs: {
        message:
          `Impossibile confermare l’avvio di ${epic}. Controlla le esecuzioni GitHub prima di riprovare.`,
      },
    };
  }
});
