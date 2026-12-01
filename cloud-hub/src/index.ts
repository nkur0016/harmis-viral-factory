import { env } from "cloudflare:workers";

const VALID_TARGETS = new Set([
	"all",
	"us",
	"in",
	"us1",
	"us2",
	"us3",
	"us4",
	"us5",
	"us6",
	"us7",
	"in1",
	"in2",
	"in3",
	"in4",
	"in5",
	"in6",
	"in7",
	"in8",
	"livecut",
]);

const VALID_ACTIONS = new Set([
	"short",
	"long",
	"daily",
	"daily15",
	"reverse_viral",
	"comments",
	"closing",
	"preview",
	"experiment",
	"status",
	"refresh_tokens",
]);

interface TelegramUpdate {
	message?: {
		chat?: { id?: number | string };
		text?: string;
	};
	callback_query?: {
		id: string;
		data?: string;
		message?: { chat?: { id?: number | string } };
	};
}

interface WorkflowRun {
	id: number;
	name?: string;
	status?: string;
	conclusion?: string | null;
	html_url?: string;
	created_at?: string;
	event?: string;
}

interface DispatchPayload {
	workflow:
		| "ten-channel-network.yml"
		| "mobile-command.yml"
		| "token-keepalive.yml"
		| "comment-bot.yml"
		| "daily-closing.yml"
		| "yt-empire-cloud.yml";
	inputs: Record<string, string>;
}

interface PendingQuestion {
	id?: string;
	question?: string;
	on_yes_workflow?: DispatchPayload["workflow"] | "";
	on_yes_inputs?: Record<string, string>;
	status?: string;
}

async function verifySecret(provided: string | null | undefined, expected: string | undefined): Promise<boolean> {
	if (!provided || !expected) return false;
	const encoder = new TextEncoder();
	const [a, b] = await Promise.all([
		crypto.subtle.digest("SHA-256", encoder.encode(provided)),
		crypto.subtle.digest("SHA-256", encoder.encode(expected)),
	]);
	return crypto.subtle.timingSafeEqual(a, b);
}

function parseCookie(header: string | null, name: string): string | null {
	if (!header) return null;
	for (const part of header.split(";")) {
		const idx = part.indexOf("=");
		if (idx === -1) continue;
		const k = part.slice(0, idx).trim();
		if (k === name) return decodeURIComponent(part.slice(idx + 1).trim());
	}
	return null;
}

async function isDashboardAuthorized(request: Request): Promise<boolean> {
	const url = new URL(request.url);
	const provided =
		request.headers.get("X-Harmis-Key") ||
		url.searchParams.get("key") ||
		parseCookie(request.headers.get("Cookie"), "harmis_key");
	return verifySecret(provided, env.DASHBOARD_KEY);
}

async function githubFetch(path: string, init: RequestInit = {}): Promise<Response> {
	const repo = (env.GH_REPO || "").trim();
	const token = (env.GH_TOKEN || "").trim();
	if (!repo || !token) {
		throw new Error("GitHub cloud secrets (GH_REPO / GH_TOKEN) are not configured yet.");
	}
	return fetch(`https://api.github.com/repos/${repo}${path}`, {
		...init,
		headers: {
			Authorization: `Bearer ${token}`,
			Accept: "application/vnd.github+json",
			"User-Agent": "Harmis-Cloud-Hub/1.0",
			"X-GitHub-Api-Version": "2022-11-28",
			...(init.headers || {}),
		},
	});
}

async function dispatchWorkflow(payload: DispatchPayload): Promise<{ ok: boolean; detail: string; actionsUrl: string }> {
	const repo = (env.GH_REPO || "").trim();
	const actionsUrl = repo ? `https://github.com/${repo}/actions` : "";
	const resp = await githubFetch(`/actions/workflows/${payload.workflow}/dispatches`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({
			ref: env.GH_BRANCH || "main",
			inputs: payload.inputs,
		}),
	});
	if (resp.status === 204 || resp.ok) {
		return { ok: true, detail: `Dispatched ${payload.workflow}`, actionsUrl };
	}
	const errText = (await resp.text()).slice(0, 240);
	return { ok: false, detail: `GitHub HTTP ${resp.status}: ${errText}`, actionsUrl };
}

async function listRecentRuns(limit = 8): Promise<WorkflowRun[]> {
	const resp = await githubFetch(`/actions/runs?per_page=${limit}`);
	if (!resp.ok) {
		throw new Error(`GitHub runs HTTP ${resp.status}`);
	}
	const data = (await resp.json()) as { workflow_runs?: WorkflowRun[] };
	return data.workflow_runs || [];
}

async function tgApi(method: string, body: Record<string, unknown>): Promise<void> {
	const token = (env.TELEGRAM_BOT_TOKEN || "").trim();
	if (!token) return;
	const resp = await fetch(`https://api.telegram.org/bot${token}/${method}`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(body),
	});
	if (!resp.ok) {
		console.error("telegram_api_error", method, resp.status, (await resp.text()).slice(0, 200));
	}
}

async function getRepoVar(name: string): Promise<string | null> {
	try {
		const resp = await githubFetch(`/actions/variables/${name}`);
		if (!resp.ok) return null;
		const data = (await resp.json()) as { value?: string };
		return data.value ?? null;
	} catch {
		return null;
	}
}

async function setRepoVar(name: string, value: string): Promise<boolean> {
	const patch = await githubFetch(`/actions/variables/${name}`, {
		method: "PATCH",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ name, value }),
	});
	if (patch.status === 204 || patch.ok) return true;
	const create = await githubFetch(`/actions/variables`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ name, value }),
	});
	return create.ok;
}

function mainKeyboard(): Record<string, unknown> {
	return {
		inline_keyboard: [
			[
				{ text: "🏆 Run Tier-1 Empire (5-Ch)", callback_data: "cmd:empire:all" },
				{ text: "⚡ Run ch01 (3D Science)", callback_data: "cmd:empire:ch01_visual_curiosity" },
			],
			[
				{ text: "🚀 Run in1 (1L+1S)", callback_data: "cmd:run:in1" },
				{ text: "🚀 Run in3 (1L+1S)", callback_data: "cmd:run:in3" },
			],
			[
				{ text: "💬 Auto-Comment Sweep", callback_data: "cmd:comments" },
				{ text: "📊 Cloud Status", callback_data: "cmd:runs" },
			],
			[
				{ text: "🔐 Refresh OAuth Tokens", callback_data: "cmd:tokens" },
			],
		],
	};
}

export function parseMobileCommand(rawText: string): {
	kind: "help" | "runs" | "dispatch" | "error";
	message?: string;
	dispatch?: DispatchPayload;
} {
	const text = rawText.trim();
	if (!text || text === "/start" || text === "/help") {
		return {
			kind: "help",
			message: [
				"☁️ Harmis 24/7 Cloud Mobile Remote (Zero Laptop Needed)",
				"",
				"Commands:",
				"• /runs or /status — Live cloud runs & links",
				"• /run in1 — Daily wave (in1, us5, us1, in, us, all)",
				"• /preview in1 — Fast 1-Short cloud render + upload",
				"• /short in1 <your topic> — Custom 9:16 Short + upload",
				"• /long us5 <your topic> — Custom 16:9 Doc + upload",
				"• /try <idea> — Run any new experiment on in1 in cloud",
				"• /tokens — Refresh all YouTube/IG OAuth tokens",
				"",
				"Ya neeche diye buttons tap kijiye 👇",
			].join("\n"),
		};
	}

	const parts = text.split(/\s+/);
	const cmd = parts[0].toLowerCase().replace(/@\w+$/, "");
	const arg1 = (parts[1] || "").toLowerCase();
	const rest = parts.slice(2).join(" ").trim();

	if (cmd === "/runs" || cmd === "/status") {
		return { kind: "runs" };
	}

	if (cmd === "/tokens") {
		return {
			kind: "dispatch",
			dispatch: { workflow: "token-keepalive.yml", inputs: {} },
		};
	}

	if (cmd === "/empire") {
		const ch = arg1 || "all";
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "yt-empire-cloud.yml",
				inputs: { channel: ch, upload: "true", privacy: "public" },
			},
		};
	}

	if (cmd === "/run" || cmd === "/daily") {
		const target = arg1 || "in1";
		if (!VALID_TARGETS.has(target)) {
			return { kind: "error", message: `Unknown channel '${target}'. Try: in1, us5, us1, in, us, all` };
		}
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "ten-channel-network.yml",
				inputs: { target, preview: "false", privacy: "public", immediate: "false" },
			},
		};
	}

	if (cmd === "/preview") {
		const target = arg1 || "in1";
		if (!VALID_TARGETS.has(target)) {
			return { kind: "error", message: `Unknown channel '${target}'. Try: in1, us5, us1` };
		}
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "preview", channel: target, topic: rest, privacy: "public", upload: "true" },
			},
		};
	}

	if (cmd === "/short" || cmd === "/long") {
		const action = cmd === "/short" ? "short" : "long";
		const channel = VALID_TARGETS.has(arg1) ? arg1 : "in1";
		const topic = VALID_TARGETS.has(arg1) ? rest : parts.slice(1).join(" ").trim();
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action, channel, topic, privacy: "public", upload: "true" },
			},
		};
	}

	if (cmd === "/try" || cmd === "/experiment") {
		const channel = VALID_TARGETS.has(arg1) ? arg1 : "in1";
		const topic = VALID_TARGETS.has(arg1) ? rest : parts.slice(1).join(" ").trim();
		if (!topic) {
			return { kind: "error", message: "Usage: /try <new topic or experiment idea> (or /try us5 <idea>)" };
		}
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "experiment", channel, topic, privacy: "public", upload: "true" },
			},
		};
	}

	if (cmd === "/run15" || cmd === "/daily15") {
		const target = VALID_TARGETS.has(arg1) ? arg1 : "all";
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "ten-channel-network.yml",
				inputs: { target, preview: "false", privacy: "public", immediate: "false", shorts_per_channel: "15" },
			},
		};
	}

	if (cmd === "/reverse" || cmd === "/viral") {
		const topic = parts.slice(1).join(" ").trim();
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "reverse_viral", channel: "in1", topic, privacy: "public", upload: "true" },
			},
		};
	}

	if (cmd === "/comments" || cmd === "/dm") {
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "comment-bot.yml",
				inputs: {},
			},
		};
	}

	if (cmd === "/closing" || cmd === "/report") {
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "closing", channel: "all", topic: "", privacy: "public", upload: "true" },
			},
		};
	}

	// Natural-Language Hindi / Hinglish / English + Shared URL Auto-Router (Zero Slash Needed!)
	const low = text.toLowerCase();
	if (/https?:\/\/(www\.)?(youtube\.com|youtu\.be)\//i.test(text) || low.includes("reverse engineer")) {
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "reverse_viral", channel: "in1", topic: text.slice(0, 240), privacy: "public", upload: "true" },
			},
		};
	}
	if (/(comment|auto dm|reply|कमेंट|डीएम)/i.test(text)) {
		return { kind: "dispatch", dispatch: { workflow: "comment-bot.yml", inputs: {} } };
	}
	if (/(closing|क्लोजिंग|daily report|aaj ka report)/i.test(text)) {
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "closing", channel: "all", topic: "", privacy: "public", upload: "true" },
			},
		};
	}
	if (/(15 video|15 वीडियो|10 channel|10 चैनल)/i.test(text)) {
		const mCh = low.match(/\b(in[1-5]|us[1-5]|all|in|us)\b/);
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "ten-channel-network.yml",
				inputs: { target: mCh ? mCh[1] : "all", preview: "false", privacy: "public", immediate: "false", shorts_per_channel: "15" },
			},
		};
	}
	if (/(video|वीडियो|short|reel|post|पोस्ट|upload|अपलोड|banao|बनाओ|chatgpt\.com\/share)/i.test(text)) {
		const mCh = low.match(/\b(in[1-5]|us[1-5])\b/);
		return {
			kind: "dispatch",
			dispatch: {
				workflow: "mobile-command.yml",
				inputs: { action: "short", channel: mCh ? mCh[1] : "in1", topic: text.slice(0, 240), privacy: "public", upload: "true" },
			},
		};
	}

	return {
		kind: "error",
		message: "Command samajh nahi aaya. /help bhejiye ya neeche buttons use kariye.",
	};
}

async function handleTelegramUpdate(update: TelegramUpdate): Promise<void> {
	const cb = update.callback_query;
	const chatIdRaw = cb?.message?.chat?.id ?? update.message?.chat?.id;
	if (chatIdRaw === undefined || chatIdRaw === null) return;
	const chatId = String(chatIdRaw);

	if (cb?.id) {
		await tgApi("answerCallbackQuery", { callback_query_id: cb.id });
	}

	const expectedChat = (env.TELEGRAM_CHAT_ID || "").trim();
	if (!expectedChat || !/^-?\d+$/.test(expectedChat)) {
		await tgApi("sendMessage", {
			chat_id: chatId,
			text: `Your Telegram Chat ID is: ${chatId}\nSave this as TELEGRAM_CHAT_ID in .env / GitHub Secrets / Cloudflare Worker to lock this bot exclusively to your phone.`,
		});
		return;
	}

	if (!(await verifySecret(chatId, expectedChat))) {
		console.warn("unauthorized_telegram_chat", { chatId });
		return;
	}

	let commandText = update.message?.text || "";
	const trimmedLower = commandText.trim().toLowerCase();

	// Bidirectional Zero-Laptop YES / NO Handler (buttons `yn:yes:<id>` OR plain text YES/NO/Haan/Nahi)
	const isCbYn = Boolean(cb?.data?.startsWith("yn:"));
	const isTextYes = /^(yes|y|haan|ha|ok|proceed|kar do|हाँ|हां)$/i.test(trimmedLower);
	const isTextNo = /^(no|n|nahi|skip|cancel|mat karo|नहीं|ना)$/i.test(trimmedLower);
	if (isCbYn || isTextYes || isTextNo) {
		let isYes = isTextYes;
		let explicitId = "";
		if (isCbYn && cb?.data) {
			const parts = cb.data.split(":");
			isYes = parts[1] === "yes";
			explicitId = parts[2] || "";
		}
		const pendingRaw = await getRepoVar("HARMIS_PENDING_Q");
		let pending: PendingQuestion = {};
		if (pendingRaw) {
			try {
				pending = JSON.parse(pendingRaw) as PendingQuestion;
			} catch {
				pending = {};
			}
		}
		const qid = explicitId || pending.id || "latest";
		await setRepoVar(
			"HARMIS_LAST_DECISION",
			JSON.stringify({
				id: qid,
				answer: isYes ? "YES" : "NO",
				answered_at_utc: new Date().toISOString(),
			}),
		);
		if (pending.id) {
			await setRepoVar("HARMIS_PENDING_Q", JSON.stringify({ ...pending, status: isYes ? "APPROVED" : "SKIPPED" }));
		}
		if (isYes && pending.on_yes_workflow) {
			const res = await dispatchWorkflow({
				workflow: pending.on_yes_workflow,
				inputs: pending.on_yes_inputs || {},
			});
			await tgApi("sendMessage", {
				chat_id: chatId,
				text: res.ok
					? `✅ YES received (${qid})!\nCloud workflow auto-started: ${pending.on_yes_workflow}\nTrack live: ${res.actionsUrl}`
					: `✅ YES saved (${qid}), dispatch note: ${res.detail}`,
				reply_markup: mainKeyboard(),
			});
		} else {
			await tgApi("sendMessage", {
				chat_id: chatId,
				text: isYes
					? `✅ YES saved in Cloud (${qid})! Antigravity cloud agent has pulled your confirmation.`
					: `🛑 NO saved in Cloud (${qid}) — skipped cleanly as instructed.`,
				reply_markup: mainKeyboard(),
			});
		}
		return;
	}

	if (cb?.data?.startsWith("cmd:")) {
		const segs = cb.data.split(":");
		if (segs[1] === "runs") commandText = "/runs";
		else if (segs[1] === "tokens") commandText = "/tokens";
		else if (segs[1] === "comments") commandText = "/comments";
		else if (segs[1] === "empire") commandText = `/empire ${segs[2] || "all"}`;
		else if (segs[1] === "run") commandText = `/run ${segs[2] || "in1"}`;
		else if (segs[1] === "preview") commandText = `/preview ${segs[2] || "in1"}`;
	}

	const parsed = parseMobileCommand(commandText);
	if (parsed.kind === "help" || parsed.kind === "error") {
		await tgApi("sendMessage", {
			chat_id: chatId,
			text: parsed.message || "Ready.",
			reply_markup: mainKeyboard(),
		});
		return;
	}

	if (parsed.kind === "runs") {
		try {
			const runs = await listRecentRuns(6);
			const lines = runs.map((r) => {
				const icon =
					r.status !== "completed"
						? "⏳"
						: r.conclusion === "success"
							? "✅"
							: "❌";
				return `${icon} ${r.name || "Workflow"} (${r.conclusion || r.status})\n${r.html_url || ""}`;
			});
			await tgApi("sendMessage", {
				chat_id: chatId,
				text: lines.length ? `📊 Recent Cloud Runs:\n\n${lines.join("\n\n")}` : "No cloud runs yet.",
				reply_markup: mainKeyboard(),
			});
		} catch (err) {
			await tgApi("sendMessage", {
				chat_id: chatId,
				text: `⚠️ Could not read cloud status: ${err instanceof Error ? err.message : String(err)}`,
			});
		}
		return;
	}

	if (parsed.kind === "dispatch" && parsed.dispatch) {
		try {
			const res = await dispatchWorkflow(parsed.dispatch);
			const text = res.ok
				? `✅ Cloud Command Queued!\nWorkflow: ${parsed.dispatch.workflow}\nParams: ${JSON.stringify(parsed.dispatch.inputs)}\nTrack live: ${res.actionsUrl}\n\nJaise hi video render & upload hoga, yahin notification aa jayega 🔔`
				: `❌ Dispatch failed: ${res.detail}`;
			await tgApi("sendMessage", { chat_id: chatId, text, reply_markup: mainKeyboard() });
		} catch (err) {
			await tgApi("sendMessage", {
				chat_id: chatId,
				text: `❌ Error dispatching job: ${err instanceof Error ? err.message : String(err)}`,
			});
		}
	}
}

function renderLoginHtml(): string {
	return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Harmis Cloud Hub — Unlock</title>
<style>
  body{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#070a1c;color:#eef2ff;display:grid;place-items:center;min-height:100vh;padding:20px}
  form{width:100%;max-width:380px;background:#11163a;border:1px solid #2b3270;border-radius:18px;padding:24px}
  h1{margin:0 0 8px;font-size:20px}
  p{margin:0 0 16px;color:#94a3b8;font-size:14px}
  input{width:100%;box-sizing:border-box;padding:12px;border-radius:12px;border:1px solid #334155;background:#0b102c;color:#fff;font-size:15px;margin-bottom:12px}
  button{width:100%;padding:12px;border-radius:12px;border:0;background:linear-gradient(90deg,#10b981,#22d3ee);color:#04120c;font-weight:800;font-size:15px;cursor:pointer}
</style>
</head>
<body>
  <form method="GET" action="/">
    <h1>☁️ Harmis Mobile Cloud Hub</h1>
    <p>Enter your private Dashboard Key to control all 10 channels from mobile without your laptop.</p>
    <input name="key" type="password" placeholder="Dashboard Access Key" required autocomplete="current-password">
    <button type="submit">Unlock Remote Control</button>
  </form>
</body>
</html>`;
}

function renderDashboardHtml(): string {
	const repo = (env.GH_REPO || "").trim();
	const actionsLink = repo ? `https://github.com/${repo}/actions` : "#";
	return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#070a1c">
<link rel="manifest" href="/manifest.webmanifest">
<title>Harmis 24/7 Cloud Control Center</title>
<style>
  :root{--bg:#070a1c;--card:#11163a;--bdr:#2b3270;--em:#10b981;--cy:#22d3ee;--acc:#ffd60a;--txt:#eef2ff;--mut:#94a3b8}
  *{box-sizing:border-box}
  body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:radial-gradient(1000px 500px at 50% -10%,#1e1b4b,var(--bg));color:var(--txt);min-height:100vh}
  .wrap{max-width:680px;margin:auto;padding:22px 16px 64px}
  header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:18px}
  h1{margin:0;font-size:21px}
  .pill{font-size:12px;font-weight:800;padding:6px 10px;border-radius:999px;background:#052e23;color:var(--em);border:1px solid #065f46}
  .card{background:var(--card);border:1px solid var(--bdr);border-radius:18px;padding:16px;margin-bottom:14px}
  .card h2{margin:0 0 12px;font-size:16px;color:#fff}
  .grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
  button.btn{padding:12px 10px;border-radius:12px;border:1px solid var(--bdr);background:#18204d;color:#fff;font-weight:700;font-size:13px;cursor:pointer;text-align:center}
  button.btn.primary{background:linear-gradient(90deg,var(--em),var(--cy));color:#04120c;border:0}
  button.btn.gold{background:linear-gradient(90deg,var(--acc),#ff9f0a);color:#111;border:0}
  label{display:block;font-size:12px;color:var(--mut);margin:8px 0 4px}
  select,input,textarea{width:100%;padding:11px 12px;border-radius:10px;border:1px solid var(--bdr);background:#0a0f2b;color:#fff;font-size:14px}
  .row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  #toast{display:none;padding:12px;border-radius:12px;margin-bottom:14px;font-size:13px;font-weight:700}
  #toast.ok{display:block;background:#052e23;border:1px solid var(--em);color:#a7f3d0}
  #toast.err{display:block;background:#3b0a0a;border:1px solid #ef4444;color:#fecaca}
  .run{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #1e2554;font-size:13px}
  .run:last-child{border-bottom:0}
  .run a{color:var(--cy);text-decoration:none;font-weight:700}
  .muted{color:var(--mut);font-size:12px}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>☁️ Harmis Cloud Hub</h1>
      <div class="muted">Zero-Laptop 24/7 Mobile Automation Control</div>
    </div>
    <span class="pill">CLOUD LIVE</span>
  </header>

  <div id="toast"></div>

  <div class="card">
    <h2>⚡ 1-Tap Cloud Triggers</h2>
    <div class="grid">
      <button class="btn primary" onclick="fire('ten-channel-network.yml',{target:'in1',preview:'false',privacy:'public',immediate:'false'})">🚀 Run in1 (NeuralVortex)</button>
      <button class="btn primary" onclick="fire('ten-channel-network.yml',{target:'us5',preview:'false',privacy:'public',immediate:'false'})">🚀 Run us5 (AI Systems)</button>
      <button class="btn" onclick="fire('ten-channel-network.yml',{target:'us1',preview:'false',privacy:'public',immediate:'false'})">🚀 Run us1 (Ancient Lab)</button>
      <button class="btn" onclick="fire('mobile-command.yml',{action:'preview',channel:'in1',topic:'',privacy:'public',upload:'true'})">🎬 Fast Preview (in1)</button>
      <button class="btn gold" onclick="fire('ten-channel-network.yml',{target:'all',preview:'false',privacy:'public',immediate:'false',shorts_per_channel:'15'})">🔥 15x10 Ch Wave (150/Day)</button>
      <button class="btn" onclick="fire('comment-bot.yml',{})">💬 Auto-Comment + Auto-DM</button>
      <button class="btn" onclick="fire('mobile-command.yml',{action:'reverse_viral',channel:'in1',topic:'',privacy:'public',upload:'true'})">🧬 Viral Reverse (HI+EN)</button>
      <button class="btn" onclick="fire('mobile-command.yml',{action:'closing',channel:'all',topic:'',privacy:'public',upload:'true'})">📋 Daily Closing Report</button>
      <button class="btn" onclick="fire('token-keepalive.yml',{})">🔐 Refresh All Tokens</button>
    </div>
  </div>

  <div class="card">
    <h2>🧪 Push New Idea / Custom Command from Mobile</h2>
    <div class="row">
      <div>
        <label>Action</label>
        <select id="action">
          <option value="short">Custom 9:16 Short + Upload</option>
          <option value="experiment">New Experiment (Short + QA + TG)</option>
          <option value="long">Custom 16:9 Documentary</option>
          <option value="preview">Fast 1-Short Preview</option>
          <option value="daily">Channel Daily Wave</option>
          <option value="status">Send Network Status to Telegram</option>
        </select>
      </div>
      <div>
        <label>Channel</label>
        <select id="channel">
          <option value="in1">in1 — NeuralVortex AI</option>
          <option value="in2">in2 — Cyber Shield</option>
          <option value="in3">in3 — Paisa Blueprint</option>
          <option value="in4">in4 — Bharat Itihas</option>
          <option value="in5">in5 — 3D Vigyan</option>
          <option value="in6">in6 — Core Mind Hindi</option>
          <option value="in7">in7 — Smart Gadget Lab</option>
          <option value="in8">in8 — AI Builder Playbook</option>
          <option value="livecut">livecut — LiveCut Verdict</option>
          <option value="us1">us1 — Ancient Human Lab</option>
          <option value="us2">us2 — Evidence Wall</option>
          <option value="us3">us3 — Deep Blueprint</option>
          <option value="us4">us4 — Abyss Cosmos</option>
          <option value="us5">us5 — AI Systems Lab</option>
          <option value="us6">us6 — Mind Forensics</option>
          <option value="us7">us7 — Autonomous Leverage</option>
          <option value="all">all — All 16 Channels</option>
        </select>
      </div>
    </div>
    <label>Topic / Experiment Idea (optional for daily/status)</label>
    <input id="topic" placeholder="e.g. 5 Free Open-Source AI Agents That Run on Any Phone">
    <div class="row">
      <div>
        <label>Privacy</label>
        <select id="privacy">
          <option value="public">Public</option>
          <option value="unlisted">Unlisted</option>
          <option value="private">Private</option>
        </select>
      </div>
      <div>
        <label>Auto-Upload</label>
        <select id="upload">
          <option value="true">Yes (if OAuth linked)</option>
          <option value="false">No (render + Telegram QA only)</option>
        </select>
      </div>
    </div>
    <button class="btn primary" style="width:100%;margin-top:12px" onclick="fireCustom()">🚀 Launch in Cloud Now</button>
  </div>

  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
      <h2 style="margin:0">📊 Live Cloud Runs</h2>
      <div>
        <button class="btn" style="padding:6px 10px;font-size:12px" onclick="loadRuns()">Refresh</button>
        <a href="${actionsLink}" target="_blank" rel="noopener" style="color:var(--cy);font-size:12px;margin-left:8px">GitHub Actions →</a>
      </div>
    </div>
    <div id="runs" class="muted">Loading cloud runs...</div>
  </div>
</div>
<script>
const toast=(msg,ok=true)=>{const t=document.getElementById('toast');t.textContent=msg;t.className=ok?'ok':'err';};
async function fire(workflow,inputs){
  toast('Dispatching '+workflow+' to cloud...',true);
  try{
    const r=await fetch('/api/dispatch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({workflow,inputs})});
    const d=await r.json();
    if(r.ok&&d.ok){toast('✅ Cloud job queued! Check Telegram @hnehalbot for upload alert.',true);setTimeout(loadRuns,2500);}
    else toast('❌ '+(d.detail||d.error||'Dispatch failed'),false);
  }catch(e){toast('❌ '+e.message,false);}
}
function fireCustom(){
  fire('mobile-command.yml',{
    action:document.getElementById('action').value,
    channel:document.getElementById('channel').value,
    topic:document.getElementById('topic').value.trim(),
    privacy:document.getElementById('privacy').value,
    upload:document.getElementById('upload').value
  });
}
async function loadRuns(){
  const box=document.getElementById('runs');
  try{
    const r=await fetch('/api/runs');
    const d=await r.json();
    if(!r.ok) throw new Error(d.error||'Failed');
    if(!d.runs||!d.runs.length){box.textContent='No cloud runs yet. Tap any button above to run your first cloud job!';return;}
    box.innerHTML=d.runs.map(x=>{
      const ic=x.status!=='completed'?'⏳':(x.conclusion==='success'?'✅':'❌');
      return '<div class="run"><div><strong>'+ic+' '+(x.name||'Workflow')+'</strong><div class="muted">'+(x.conclusion||x.status)+' • '+(x.created_at||'').slice(0,16).replace('T',' ')+' UTC</div></div><a href="'+x.html_url+'" target="_blank" rel="noopener">Logs →</a></div>';
    }).join('');
  }catch(e){box.textContent='Status unavailable: '+e.message;}
}
loadRuns();
</script>
</body>
</html>`;
}

export default {
	async fetch(request: Request, _env: unknown, ctx: ExecutionContext): Promise<Response> {
		try {
			const url = new URL(request.url);

			if (url.pathname === "/health") {
				return Response.json({
					ok: true,
					service: env.APP_NAME,
					configured: {
						telegram: Boolean(env.TELEGRAM_BOT_TOKEN),
						telegramChat: Boolean(env.TELEGRAM_CHAT_ID),
						github: Boolean(env.GH_TOKEN && env.GH_REPO),
						dashboard: Boolean(env.DASHBOARD_KEY),
					},
				});
			}

			if (url.pathname === "/telegram" && request.method === "POST") {
				const providedSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token");
				if (!(await verifySecret(providedSecret, env.TELEGRAM_WEBHOOK_SECRET))) {
					return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
				}
				const update = (await request.json()) as TelegramUpdate;
				ctx.waitUntil(
					handleTelegramUpdate(update).catch((err) => {
						console.error("telegram_handler_error", err instanceof Error ? err.message : String(err));
					}),
				);
				return Response.json({ ok: true });
			}

			if (url.pathname === "/api/runs" && request.method === "GET") {
				if (!(await isDashboardAuthorized(request))) {
					return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
				}
				const runs = await listRecentRuns(8);
				return Response.json({ ok: true, runs });
			}

			if (url.pathname === "/manifest.webmanifest") {
				return Response.json({
					name: "Harmis Autonomous Command OS",
					short_name: "Harmis OS",
					start_url: "/",
					display: "standalone",
					background_color: "#070a1c",
					theme_color: "#10b981",
					share_target: {
						action: "/share",
						method: "GET",
						params: { title: "title", text: "text", url: "url" },
					},
				});
			}

			if (url.pathname === "/sw.js") {
				return new Response("self.addEventListener('fetch', () => {});", {
					headers: { "Content-Type": "application/javascript; charset=utf-8" },
				});
			}

			if (url.pathname === "/share" && request.method === "GET") {
				if (!(await isDashboardAuthorized(request))) {
					return new Response(renderLoginHtml(), { status: 401, headers: { "Content-Type": "text/html; charset=utf-8" } });
				}
				const shared = [url.searchParams.get("title"), url.searchParams.get("text"), url.searchParams.get("url")]
					.filter(Boolean)
					.join(" ")
					.trim();
				if (shared) {
					const parsed = parseMobileCommand(shared);
					if (parsed.kind === "dispatch" && parsed.dispatch) {
						await dispatchWorkflow(parsed.dispatch);
					}
				}
				return Response.redirect(new URL("/", request.url).toString(), 302);
			}

			if (url.pathname === "/api/dispatch" && request.method === "POST") {
				if (!(await isDashboardAuthorized(request))) {
					return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
				}
				const body = (await request.json()) as Partial<DispatchPayload>;
				const wf = body.workflow;
				if (
					wf !== "ten-channel-network.yml" &&
					wf !== "mobile-command.yml" &&
					wf !== "token-keepalive.yml" &&
					wf !== "comment-bot.yml" &&
					wf !== "daily-closing.yml" &&
					wf !== "yt-empire-cloud.yml"
				) {
					return Response.json({ ok: false, error: "invalid_workflow" }, { status: 400 });
				}
				const inputs: Record<string, string> = {};
				for (const [k, v] of Object.entries(body.inputs || {})) {
					inputs[k] = String(v ?? "");
				}
				if (wf === "mobile-command.yml" && inputs.action && !VALID_ACTIONS.has(inputs.action)) {
					return Response.json({ ok: false, error: "invalid_action" }, { status: 400 });
				}
				const res = await dispatchWorkflow({ workflow: wf, inputs });
				return Response.json(res, { status: res.ok ? 200 : 502 });
			}

			if (url.pathname === "/" && request.method === "GET") {
				const ok = await isDashboardAuthorized(request);
				if (!ok) {
					return new Response(renderLoginHtml(), {
						status: 401,
						headers: { "Content-Type": "text/html; charset=utf-8" },
					});
				}
				const headers: Record<string, string> = { "Content-Type": "text/html; charset=utf-8" };
				const queryKey = url.searchParams.get("key");
				if (queryKey) {
					headers["Set-Cookie"] = `harmis_key=${encodeURIComponent(queryKey)}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=2592000`;
				}
				return new Response(renderDashboardHtml(), { status: 200, headers });
			}

			return Response.json({ ok: false, error: "not_found" }, { status: 404 });
		} catch (err) {
			console.error("worker_unhandled_error", err instanceof Error ? err.message : String(err));
			return Response.json({ ok: false, error: "internal_error" }, { status: 500 });
		}
	},
} satisfies ExportedHandler;
