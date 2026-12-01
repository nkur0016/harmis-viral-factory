import { SELF } from "cloudflare:test";
import { expect, it } from "vite-plus/test";
import { parseMobileCommand } from "../src/index.ts";

it("responds on /health", async () => {
	const response = await SELF.fetch("https://example.com/health");
	expect(response.status).toBe(200);
	const data = (await response.json()) as { ok: boolean; service: string };
	expect(data.ok).toBe(true);
	expect(data.service).toContain("Harmis");
});

it("blocks unauthorized /telegram and /api/runs", async () => {
	const tg = await SELF.fetch("https://example.com/telegram", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ message: { chat: { id: 1 }, text: "/runs" } }),
	});
	expect(tg.status).toBe(401);

	const runs = await SELF.fetch("https://example.com/api/runs");
	expect(runs.status).toBe(401);

	const home = await SELF.fetch("https://example.com/");
	expect(home.status).toBe(401);
});

it("parses mobile remote commands accurately", () => {
	expect(parseMobileCommand("/run in1").dispatch?.workflow).toBe("ten-channel-network.yml");
	const sh = parseMobileCommand("/short us5 Free Cloudflare Worker Bots");
	expect(sh.dispatch?.workflow).toBe("mobile-command.yml");
	expect(sh.dispatch?.inputs.channel).toBe("us5");
	expect(sh.dispatch?.inputs.topic).toBe("Free Cloudflare Worker Bots");
	const exp = parseMobileCommand("/try Make a viral video about local AI agents");
	expect(exp.dispatch?.inputs.action).toBe("experiment");
	expect(exp.dispatch?.inputs.channel).toBe("in1");

	const nl = parseMobileCommand("in1 pe ek AI website video post karo");
	expect(nl.dispatch?.workflow).toBe("mobile-command.yml");
	expect(nl.dispatch?.inputs.channel).toBe("in1");

	const rev = parseMobileCommand("https://youtu.be/EnMRdjBQ-vU");
	expect(rev.dispatch?.inputs.action).toBe("reverse_viral");

	const cmt = parseMobileCommand("sabhi comments aur auto dm reply karo");
	expect(cmt.dispatch?.workflow).toBe("comment-bot.yml");

	const emp = parseMobileCommand("/empire ch01_visual_curiosity");
	expect(emp.dispatch?.workflow).toBe("yt-empire-cloud.yml");
	expect(emp.dispatch?.inputs.channel).toBe("ch01_visual_curiosity");
});

it("serves installable PWA manifest with mobile share_target", async () => {
	const m = await SELF.fetch("https://example.com/manifest.webmanifest");
	expect(m.status).toBe(200);
	const data = (await m.json()) as { short_name: string; share_target: { action: string } };
	expect(data.short_name).toBe("Harmis OS");
	expect(data.share_target.action).toBe("/share");
});
