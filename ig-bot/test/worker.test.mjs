import test from "node:test";
import assert from "node:assert/strict";

import worker, {
  igGraphHost,
  isFuzzyKeywordMatch,
  normalizeIgPath,
  normalizeVaultUrl,
  publicDetailReplies,
  resolveVideoPack,
  viewerWantsGuide,
} from "../src/worker.js";

function createMockKV(initial = {}) {
  const store = new Map(Object.entries(initial));
  return {
    store,
    async get(key) {
      return store.has(key) ? store.get(key) : null;
    },
    async put(key, val) {
      store.set(key, String(val));
    },
    async delete(key) {
      store.delete(key);
    },
  };
}

function createEnv(kvInitial = {}, extra = {}) {
  return {
    STATE: createMockKV(kvInitial),
    GRAPH_VERSION: "v21.0",
    IG_HANDLE: "neuralvortex_ai",
    DEFAULT_LINK: "https://nkur0016.github.io/vault/",
    CATALOG_URL: "https://invalid.local/catalog.json",
    ...extra,
  };
}

test("normalizeVaultUrl rewrites legacy GitHub Pages hosts to nkur0016 vault", () => {
  assert.equal(
    normalizeVaultUrl("https://neuralvortex-ai.github.io/vault/guides/free-ai-website-kit.pdf"),
    "https://nkur0016.github.io/vault/guides/free-ai-website-kit.pdf",
  );
  assert.equal(
    normalizeVaultUrl("https://nkur0016.github.io/harmis-viral-factory/guides/x.pdf"),
    "https://nkur0016.github.io/vault/guides/x.pdf",
  );
});

test("isFuzzyKeywordMatch & viewerWantsGuide handle exact, swap typos, intent, and praise", () => {
  assert.equal(isFuzzyKeywordMatch("BULID", "BUILD"), true);
  assert.equal(isFuzzyKeywordMatch("GOOGEL", "GOOGLE"), true);
  assert.equal(viewerWantsGuide("BUILD", "BUILD"), true);
  assert.equal(viewerWantsGuide("bulid pls 🙌", "BUILD"), true);
  assert.equal(viewerWantsGuide("bhai link bhejo", ""), true);
  assert.equal(viewerWantsGuide("पीडीएफ दो", ""), true);
  assert.equal(viewerWantsGuide("nice video bro 🔥", "BUILD"), false);
});

test("igGraphHost & normalizeIgPath route IG vs EAA tokens properly", () => {
  assert.equal(igGraphHost("IGQWRtesttoken"), "https://graph.instagram.com");
  assert.equal(igGraphHost("EAABtesttoken"), "https://graph.facebook.com");

  assert.equal(normalizeIgPath("IGQWRtesttoken", "17841400", "me/messages"), "me/messages");
  assert.equal(normalizeIgPath("EAABtesttoken", "17841400", "me/messages"), "17841400/messages");
  assert.equal(normalizeIgPath("EAABtesttoken", "17841400", "me/media"), "17841400/media");
});

test("resolveVideoPack resolves KV vmap, caption keyword, and suppresses non-guide videos", async () => {
  const env = createEnv({
    "vmap:youtube:vid123": JSON.stringify({
      platform: "youtube",
      video_id: "vid123",
      title: "Custom Video",
      keyword: "BUILD",
      link: "https://neuralvortex-ai.github.io/vault/guides/free-ai-website-kit.pdf",
    }),
  });

  const fromKv = await resolveVideoPack(env, { platform: "youtube", videoId: "vid123", title: "Custom Video" });
  assert.equal(fromKv.hasGuide, true);
  assert.equal(fromKv.keyword, "BUILD");
  assert.equal(fromKv.link, "https://nkur0016.github.io/vault/guides/free-ai-website-kit.pdf");

  const fromCap = await resolveVideoPack(env, {
    platform: "instagram",
    videoId: "ig999",
    title: "AI Notes Trick",
    description: "Comment NOTES for the free PDF guide!",
  });
  assert.equal(fromCap.hasGuide, true);
  assert.equal(fromCap.keyword, "NOTES");
  assert.match(fromCap.link, /notebooklm-study-kit\.pdf$/);

  const nonGuide = await resolveVideoPack(env, {
    platform: "youtube",
    videoId: "game1",
    title: "BGMI Clutch Highlights",
    description: "Insane 1v4 squad wipe!",
  });
  assert.equal(nonGuide.hasGuide, false);
});

test("GET /, GET /setup, webhook verification, and auth guard work cleanly", async () => {
  const env = createEnv({
    "cloud:yt_tokens": JSON.stringify({ in1: { refresh_token: "rt1" } }),
    "cloud:ig_tokens": JSON.stringify({ in1: { token: "IGtest", user_id: "123", handle: "neuralvortex_ai" } }),
    "cloud:config": JSON.stringify({ VERIFY_TOKEN: "test_vt_123" }),
    "cfg:ADMIN_KEY": "super_secret_admin_key_1234",
  });

  const statusRes = await worker.fetch(new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/"), env, { waitUntil() {} });
  assert.equal(statusRes.status, 200);
  const statusJson = await statusRes.json();
  assert.equal(statusJson.ok, true);
  assert.match(statusJson.service, /v4\.5/);
  assert.equal(statusJson.setup_url, "https://neuralvortex-ig-bot.nkur-harmis.workers.dev/setup");
  assert.equal(statusJson.yt_channels_synced, 1);
  assert.equal(statusJson.ig_accounts_synced, 1);
  assert.equal(statusJson.ig_accounts[0].handle, "neuralvortex_ai");

  const setupRes = await worker.fetch(new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/setup"), env, { waitUntil() {} });
  assert.equal(setupRes.status, 200);
  const setupHtml = await setupRes.text();
  assert.match(setupHtml, /\/api\/connect-ig/);
  assert.match(setupHtml, /v4\.5/);
  assert.match(setupHtml, /paisablueprintin/);
  assert.match(setupHtml, /cybershieldin/);

  const verifyOk = await worker.fetch(
    new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/?hub.mode=subscribe&hub.verify_token=test_vt_123&hub.challenge=98765"),
    env,
    { waitUntil() {} },
  );
  assert.equal(verifyOk.status, 200);
  assert.equal(await verifyOk.text(), "98765");

  const verifyBad = await worker.fetch(
    new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=98765"),
    env,
    { waitUntil() {} },
  );
  assert.equal(verifyBad.status, 403);

  const unauthRes = await worker.fetch(
    new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/api/connect-ig", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: "IGtest" }),
    }),
    env,
    { waitUntil() {} },
  );
  assert.equal(unauthRes.status, 401);
});

test("Meta comment webhook enforces zero-miss KV deduplication on failure vs success", async () => {
  const originalFetch = globalThis.fetch;
  try {
    const env = createEnv({
      "cloud:ig_tokens": JSON.stringify({
        in1: { token: "EAAB_test_token", user_id: "1784140099", handle: "neuralvortex_ai" },
      }),
      "ig_cap:media_1": "Free AI Website in 5 Mins! Comment BUILD",
    });

    const payload = JSON.stringify({
      entry: [
        {
          id: "1784140099",
          changes: [
            {
              field: "comments",
              value: {
                id: "comment_abc_1",
                text: "BULID pls",
                from: { id: "viewer_42", username: "testviewer" },
                media: { id: "media_1" },
              },
            },
          ],
        },
      ],
    });

    // 1. Simulate Meta Graph API failure -> comment MUST NOT be marked replied in KV
    let failCalls = 0;
    globalThis.fetch = async () => {
      failCalls++;
      return new Response("upstream error", { status: 500 });
    };
    const pending1 = [];
    const res1 = await worker.fetch(
      new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/", { method: "POST", body: payload }),
      env,
      { waitUntil(p) { pending1.push(p); } },
    );
    assert.equal(res1.status, 200);
    await Promise.all(pending1);
    assert.equal(failCalls, 2);
    assert.equal(await env.STATE.get("ig_c:comment_abc_1"), null);

    // 2. Simulate Meta Graph API success -> comment IS marked replied and targets graph.facebook.com/<userId>/messages
    const seenUrls = [];
    globalThis.fetch = async (url) => {
      seenUrls.push(String(url));
      return new Response(JSON.stringify({ id: "ok_1" }), { status: 200 });
    };
    const pending2 = [];
    const res2 = await worker.fetch(
      new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/", { method: "POST", body: payload }),
      env,
      { waitUntil(p) { pending2.push(p); } },
    );
    assert.equal(res2.status, 200);
    await Promise.all(pending2);
    assert.equal(await env.STATE.get("ig_c:comment_abc_1"), "1");
    assert.ok(seenUrls.some((u) => u.includes("https://graph.facebook.com/v21.0/1784140099/messages")));
    assert.ok(seenUrls.some((u) => u.includes("https://graph.facebook.com/v21.0/comment_abc_1/replies")));

    // 3. Re-delivering the exact same webhook skips duplicate API calls
    const countBefore = seenUrls.length;
    const pending3 = [];
    await worker.fetch(
      new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/", { method: "POST", body: payload }),
      env,
      { waitUntil(p) { pending3.push(p); } },
    );
    await Promise.all(pending3);
    assert.equal(seenUrls.length, countBefore);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("connecting all 5 IG slots preserves all 5, /api/sync-tokens zero-wipes nothing, and replies use slot @handle", async () => {
  const originalFetch = globalThis.fetch;
  try {
    const env = createEnv({
      "cfg:ADMIN_KEY": "admin_key_5slots_1234",
      "ig_cap:m_in2": "UPI Scam Defense 2026 — Comment SAFE",
    });

    const mockProfileByToken = {
      IG_TOK_1: { user_id: "1001", username: "neuralvortex_ai" },
      IG_TOK_2: { user_id: "1002", username: "livecutverdict" },
      IG_TOK_3: { user_id: "1003", username: "paisablueprintin" },
      IG_TOK_4: { user_id: "1004", username: "ancienthumanlab" },
      IG_TOK_5: { user_id: "1005", username: "cybershieldin" },
    };

    globalThis.fetch = async (url, init) => {
      const u = String(url);
      if (u.includes("/me?fields=user_id")) {
        const auth = String(init?.headers?.Authorization || "");
        const tok = auth.replace(/^Bearer\s+/i, "").trim();
        const prof = mockProfileByToken[tok] || { user_id: "999000", username: "test_ig" };
        return new Response(JSON.stringify(prof), { status: 200 });
      }
      if (u.includes("/me/media") || u.includes("oauth2.googleapis.com")) {
        return new Response(JSON.stringify({ data: [] }), { status: 200 });
      }
      return new Response(JSON.stringify({ id: "ok_msg" }), { status: 200 });
    };

    const fiveSlots = [
      { label: "in1", user_id: "1001", handle: "neuralvortex_ai", token: "IG_TOK_1" },
      { label: "livecut", user_id: "1002", handle: "livecutverdict", token: "IG_TOK_2" },
      { label: "in3", user_id: "1003", handle: "paisablueprintin", token: "IG_TOK_3" },
      { label: "us1", user_id: "1004", handle: "ancienthumanlab", token: "IG_TOK_4" },
      { label: "in2", user_id: "1005", handle: "cybershieldin", token: "IG_TOK_5" },
    ];

    for (const s of fiveSlots) {
      const r = await worker.fetch(
        new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/api/connect-ig", {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-admin-key": "admin_key_5slots_1234" },
          body: JSON.stringify(s),
        }),
        env,
        { waitUntil() {} },
      );
      const j = await r.json();
      assert.equal(j.ok, true);
    }

    // Verify all 5 remain preserved in KV and empty instagram_tokens sync never wipes them
    const syncRes = await worker.fetch(
      new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/api/sync-tokens", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-admin-key": "admin_key_5slots_1234" },
        body: JSON.stringify({ youtube_tokens: { in1: { refresh_token: "rt" } }, instagram_tokens: {} }),
      }),
      env,
      { waitUntil() {} },
    );
    const syncJson = await syncRes.json();
    assert.equal(syncJson.ok, true);
    assert.equal(syncJson.ig_accounts, 5);

    const statusJson = await (
      await worker.fetch(new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/"), env, { waitUntil() {} })
    ).json();
    assert.equal(statusJson.ig_accounts_synced, 5);

    // Verify dynamic handle helper & @cybershieldin comment reply
    assert.ok(publicDetailReplies("cybershieldin").every((msg) => msg.includes("@cybershieldin") && !msg.includes("@neuralvortex_ai")));

    const sentReplies = [];
    globalThis.fetch = async (url, init) => {
      const u = String(url);
      if (u.includes("/replies") && init?.body) {
        sentReplies.push(String(init.body));
      }
      return new Response(JSON.stringify({ id: "ok_reply" }), { status: 200 });
    };

    const webhookPayload = JSON.stringify({
      entry: [
        {
          id: "1005",
          changes: [
            {
              field: "comments",
              value: {
                id: "c_in2_1",
                text: "SAFE",
                from: { id: "v_99", username: "rahul" },
                media: { id: "m_in2" },
              },
            },
          ],
        },
      ],
    });
    const pending = [];
    await worker.fetch(
      new Request("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/", { method: "POST", body: webhookPayload }),
      env,
      { waitUntil(p) { pending.push(p); } },
    );
    await Promise.all(pending);
    assert.equal(sentReplies.length, 1);
    assert.match(decodeURIComponent(sentReplies[0]), /@cybershieldin/);
    assert.doesNotMatch(decodeURIComponent(sentReplies[0]), /@neuralvortex_ai/);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
