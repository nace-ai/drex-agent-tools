import type { ExtensionAPI } from "@oh-my-pi/pi-coding-agent";
import { configFromEnv, decide, type DecideInput } from "./drex-client";

const DESCRIPTION = `Ask Drex, a decision model, typed questions about a piece of state and get calibrated probabilities back.
Use it when the next step depends on a judgment call: is this urgent, which option fits, how severe is it.
Question types:
- noul: a yes/no question. Returns the probability of yes.
- choice: pick one option. criteria is an object of option name to what it means. Returns the chosen option and a probability for each.
- score: rate on ordered levels. criteria is an array of level names, lowest first. Returns an expected level and a probability for each level.
Several questions about the same state go in one call. Read the probabilities, then act on them.`;

export default function drexDecide(pi: ExtensionAPI) {
	const z = pi.zod;
	const instructions = z.string().describe("The question to ask about the state.");
	const question = z.union([
		z.object({ type: z.literal("noul"), instructions }),
		z.object({
			type: z.literal("choice"),
			instructions,
			criteria: z.record(z.string(), z.string()).describe("Option name to what that option means."),
		}),
		z.object({
			type: z.literal("score"),
			instructions,
			criteria: z.array(z.string()).describe("Ordered level names, lowest first."),
		}),
	]);

	pi.setLabel("Drex");
	pi.registerTool({
		name: "drex_decide",
		label: "Drex decide",
		description: DESCRIPTION,
		parameters: z.object({
			state: z.string().describe("What to decide about: the situation, message, log or text."),
			questions: z.record(z.string(), question).describe("Question id to question. At least one."),
			model: z.string().optional().describe("Drex model. Leave unset to use the configured default."),
		}),
		loadMode: "essential",
		async execute(_toolCallId, params, signal) {
			const result = await decide(params as DecideInput, configFromEnv(process.env), signal);
			if (!result.ok) {
				return { content: [{ type: "text", text: result.error }], details: { error: result.error }, isError: true };
			}
			return {
				content: [{ type: "text", text: `${result.summary}\n${result.text}` }],
				details: result.response,
			};
		},
	});
}
