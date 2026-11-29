import { bindings, defineConfig } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

export default defineConfig({
	worker: {
		name: "harmis-cloud-hub",
		compatibilityDate: "2026-11-29",
		compatibilityFlags: ["nodejs_compat"],
		observability: {
			enabled: true,
			logs: {
				enabled: true,
			},
			traces: {
				enabled: true,
			},
		},
		entrypoint,
		env: {
			APP_NAME: bindings.text("Harmis Viral Factory Cloud Hub"),
			GH_BRANCH: bindings.text("main"),
			TELEGRAM_BOT_TOKEN: bindings.secret(),
			TELEGRAM_CHAT_ID: bindings.secret(),
			TELEGRAM_WEBHOOK_SECRET: bindings.secret(),
			GH_TOKEN: bindings.secret(),
			GH_REPO: bindings.secret(),
			DASHBOARD_KEY: bindings.secret(),
		},
	},
});
