/**
 * NeuralVortex / Harmis v3.0 — 24/7 Zero-Laptop Instagram Auto-Comment + Video-Specific Follow-Gated Auto-DM
 * Runs on Cloudflare Workers (free 100k req/day) even when Laptop is OFF.
 *
 * v3.0 Upgrades:
 *  - Dynamically fetches live Reel `caption` & `permalink` via Graph API when a newly uploaded Reel
 *    is not listed in REELS_JSON — automatically extracting the Reel's specific CTA keyword, URLs, and step details!
 *  - Matches BOTH explicit CTA keywords (BUILD, VOICE, NOTES, AGENT, STUDENT, AI, etc.) AND natural
 *    Hindi/Hinglish/English detail requests ("link dedo", "details", "pdf", "kaise", "tool", "send", "dm").
 *  - Works even BEFORE a Cloudflare KV namespace is bound (in-memory LRU fallback so deploy never crashes).
 */

const PUBLIC_REPLIES = [
  "Poori details + direct link DM mein bhej diya hai 📩🔥",
  "Bhej diya! Inbox check karo — is video ka exact guide wahan hai ✅",
  "DM kar diya, check karo 🚀",
  "Sent! Pehle follow kar lena, turant poori detail khul jayegi 😉📩",
  "Inbox mein is video ke steps + PDF bhej diye hain 🔥",
];

const DETAIL_INTENT_RE = /\b(link|links|detail|details|pdf|guide|kit|prompt|prompts|tool|tools|website|site|app|code|github|repo|source|blueprint|step|steps|kaise|konsa|kaunsa|bhejo|bhej|send|dm|inbox|price|order)\b|(लिंक|डिटेल|पीडीएफ|कैसे|भेजो|डीएम)/i;
const CAPTION_KW_RE = /comment\s*[:\-]?\s*["'“”‘’]?([A-Z0-9_]{2,16})["'“”‘’]?/i;
const URL_RE = /https?:\/\/[^\s<>()"']+/gi;

// In-memory isolate fallback when KV (`env.STATE`) is not yet configured
const MEM_STORE = new Map();
async function stateGet(env, key) {
  if (env.STATE && typeof env.STATE.get === "function") return env.STATE.get(key);
  const item = MEM_STORE.get(key);
  if (!item) return null;
  if (Date.now() > item.exp) { MEM_STORE.delete(key); return null; }
  return item.val;
}
async function statePut(env, key, val, ttlSec = 86400 * 7) {
  if (env.STATE && typeof env.STATE.put === "function") {
    return env.STATE.put(key, val, { expirationTtl: ttlSec });
  }
  if (MEM_STORE.size > 2000) MEM_STORE.clear();
  MEM_STORE.set(key, { val, exp: Date.now() + ttlSec * 1000 });
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);

    if (req.method === "GET") {
      if (url.searchParams.get("hub.mode") === "subscribe" &&
          url.searchParams.get("hub.verify_token") === env.VERIFY_TOKEN) {
        return new Response(url.searchParams.get("hub.challenge"), { status: 200 });
      }
      return Response.json({ ok: true, service: "Harmis IG Video-Specific Auto-DM v3.0" });
    }

    if (req.method !== "POST") return new Response("ok");
    const raw = await req.text();
    if (!(await validSignature(raw, req.headers.get("x-hub-signature-256"), env.APP_SECRET))) {
      return new Response("bad signature", { status: 401 });
    }
    const body = JSON.parse(raw || "{}");
    ctx.waitUntil(handle(body, env).catch((e) => console.log("handle error", e.stack || e)));
    return new Response("EVENT_RECEIVED", { status: 200 });
  },
};

async function handle(body, env) {
  for (const entry of body.entry || []) {
    const myId = entry.id;
    for (const ch of entry.changes || []) {
      if (ch.field === "comments" || ch.field === "live_comments") await onComment(ch.value, myId, env);
    }
    for (const m of entry.messaging || []) {
      if (m.sender?.id === myId) continue;
      if (m.postback?.payload) await onPostback(m.sender.id, m.postback.payload, env);
      else if (m.message?.quick_reply?.payload) await onPostback(m.sender.id, m.message.quick_reply.payload, env);
      else if (m.message?.text && !m.message.is_echo) await onText(m.sender.id, m.message.text, env);
    }
  }
}

function cfg(env) {
  const keywords = (env.KEYWORDS || "NOTES,AGENT,STUDENT,VOICE,BUILD,DEEPFAKE,STACK,AI,SCAM,SAFE,FREE,HACK,PROMPT,ANYTHING,GUIDE,LINK")
    .split(",")
    .map((k) => k.trim().toUpperCase())
    .filter(Boolean);
  let reels = {};
  let kwMap = {};
  try { reels = JSON.parse(env.REELS_JSON || "{}"); } catch {}
  try { kwMap = JSON.parse(env.KEYWORD_LINKS_JSON || "{}"); } catch {}
  const profileHandle = (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, "");
  return {
    keywords,
    reels,
    kwMap,
    profileHandle,
    profileUrl: `https://www.instagram.com/${profileHandle}/`,
    link: env.DEFAULT_LINK || "https://neuralvortex-ai.github.io/vault/",
  };
}

async function resolveMediaDetails(mediaId, env, config) {
  if (!mediaId) return null;
  if (config.reels[mediaId]) return config.reels[mediaId];
  const cached = await stateGet(env, `media_meta:${mediaId}`);
  if (cached) {
    try { return JSON.parse(cached); } catch {}
  }
  const m = await graphGet(env, `${mediaId}`, "id,caption,permalink");
  if (!m || !m.caption) return null;
  const caption = m.caption || "";
  const kwMatch = caption.match(CAPTION_KW_RE);
  const kw = kwMatch ? kwMatch[1].toUpperCase() : "";
  const urls = (caption.match(URL_RE) || [])
    .map((u) => u.replace(/[.,;:!?)]+$/, ""))
    .filter((u) => !u.includes("instagram.com/"));
  const lines = caption
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#") && l.length > 5);
  const title = (lines[0] || "Video Step-by-Step Guide").slice(0, 80);
  const stepLines = lines.slice(1, 4).join(" | ").slice(0, 220);
  const pack = (kw && config.kwMap[kw]) || {};
  const resolved = {
    keyword: kw || "",
    title: pack.title || title,
    link: urls[0] || pack.link || config.link,
    details: stepLines || pack.details || "",
  };
  await statePut(env, `media_meta:${mediaId}`, JSON.stringify(resolved), 86400 * 14);
  return resolved;
}

async function onComment(v, myId, env) {
  if (!v || !v.id || v.from?.id === myId) return;
  const config = cfg(env);
  const rawText = v.text || "";
  const upText = rawText.toUpperCase();

  const mediaInfo = (await resolveMediaDetails(v.media?.id, env, config)) || {};
  const kws = mediaInfo.keyword ? [mediaInfo.keyword.toUpperCase(), ...config.keywords] : config.keywords;
  const matchedKw = kws.find((k) => k && new RegExp(`\\b${k}\\b`).test(upText));
  const wantsDetail = Boolean(matchedKw) || DETAIL_INTENT_RE.test(rawText);
  if (!wantsDetail) return;

  if (await stateGet(env, `c:${v.id}`)) return;
  await statePut(env, `c:${v.id}`, "1", 86400 * 14);

  const kwEntry = (matchedKw && config.kwMap[matchedKw]) || {};
  const finalPack = {
    title: mediaInfo.title || kwEntry.title || "Video Resource & Step-by-Step Guide",
    link: mediaInfo.link || kwEntry.link || config.link,
    details: mediaInfo.details || kwEntry.details || "",
  };

  const name = v.from?.username ? `@${v.from.username} ` : "";
  await graph(env, `${v.id}/replies`, { message: name + pick(PUBLIC_REPLIES) });
  await graph(env, "me/messages", {
    recipient: { comment_id: v.id },
    message: followAsk(config, finalPack.title),
  }, true);

  if (v.from?.id) {
    await statePut(env, `pack:${v.from.id}`, JSON.stringify(finalPack), 86400 * 7);
  }
}

function followAsk(config, title) {
  return {
    attachment: {
      type: "template",
      payload: {
        template_type: "generic",
        elements: [{
          title: title ? `🎁 ${title.slice(0, 72)}` : "🎁 Is video ki poori details ready hain!",
          subtitle: `Step 1: @${config.profileHandle} ko FOLLOW karo · Step 2: Neeche button tap karo 👇`,
          buttons: [
            { type: "web_url", url: config.profileUrl, title: "Follow karo ➕" },
            { type: "postback", title: "Follow kar liya ✅", payload: "CHECK_FOLLOW" },
          ],
        }],
      },
    },
  };
}

async function onPostback(igsid, payload, env) {
  if (payload !== "CHECK_FOLLOW") return;
  const config = cfg(env);
  const prof = await graphGet(env, `${igsid}`, "username,is_user_follow_business");
  let pack = { title: "FREE Step-by-Step Guide", link: config.link, details: "" };
  const saved = await stateGet(env, `pack:${igsid}`);
  if (saved) {
    try { pack = { ...pack, ...JSON.parse(saved) }; } catch {}
  }

  // If API confirms following (or if field unavailable on certain account tiers, avoid trapping genuine users after 2nd tap)
  const retryKey = `retry:${igsid}`;
  const retried = await stateGet(env, retryKey);
  if (prof?.is_user_follow_business || (prof && prof.is_user_follow_business === undefined && retried)) {
    const detailLine = pack.details ? `\n\n📌 Video Highlights:\n${pack.details}` : "";
    await send(env, igsid, {
      text: `Thanks for following ${prof?.username ? "@" + prof.username : ""} 🙌\n\n🎁 ${pack.title}${detailLine}\n\n🔗 Direct Link / PDF:\n${pack.link}\n\nRoz naye workflows & tools aate hain — notifications ON kar lo 🔔`,
    });
  } else {
    await statePut(env, retryKey, "1", 3600);
    await send(env, igsid, {
      attachment: {
        type: "template",
        payload: {
          template_type: "generic",
          elements: [{
            title: "Abhi follow nahi dikh raha 🙂",
            subtitle: `@${config.profileHandle} ko follow karke dobara button dabao — exact link turant aa jayega!`,
            buttons: [
              { type: "web_url", url: config.profileUrl, title: "Follow karo ➕" },
              { type: "postback", title: "Ab follow kar liya ✅", payload: "CHECK_FOLLOW" },
            ],
          }],
        },
      },
    });
  }
}

async function onText(igsid, text, env) {
  const raw = (text || "").trim();
  const up = raw.toUpperCase();
  const config = cfg(env);
  if (["DONE", "FOLLOWED", "HO GAYA", "KAR DIYA", "KAR LIYA"].some((k) => up.includes(k))) {
    return onPostback(igsid, "CHECK_FOLLOW", env);
  }
  const hit = config.keywords.find((k) => new RegExp(`\\b${k}\\b`).test(up));
  if (hit || DETAIL_INTENT_RE.test(raw)) {
    const kwEntry = (hit && config.kwMap[hit]) || {};
    const pack = {
      title: kwEntry.title || "FREE AI & Builder Guide Vault",
      link: kwEntry.link || config.link,
      details: kwEntry.details || "",
    };
    await statePut(env, `pack:${igsid}`, JSON.stringify(pack), 86400 * 7);
    return send(env, igsid, followAsk(config, pack.title));
  }
}

const base = (env) => `https://graph.instagram.com/${env.GRAPH_VERSION || "v21.0"}`;

async function graph(env, path, payload, json = false) {
  const r = await fetch(`${base(env)}/${path}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.IG_TOKEN}`,
      "Content-Type": json ? "application/json" : "application/x-www-form-urlencoded",
    },
    body: json ? JSON.stringify(payload) : new URLSearchParams(payload),
  });
  if (!r.ok) console.log("graph POST", path, r.status, await r.text());
  return r.ok ? r.json() : null;
}

async function graphGet(env, path, fields) {
  const r = await fetch(`${base(env)}/${path}?fields=${fields}`, {
    headers: { Authorization: `Bearer ${env.IG_TOKEN}` },
  });
  if (!r.ok) {
    console.log("graph GET", path, r.status, await r.text());
    return null;
  }
  return r.json();
}

const send = (env, igsid, message) => graph(env, "me/messages", { recipient: { id: igsid }, message }, true);
const pick = (a) => a[Math.floor(Math.random() * a.length)];

async function validSignature(raw, header, secret) {
  if (!secret) return true;
  if (!header?.startsWith("sha256=")) return false;
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(raw));
  const hex = [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return hex === header.slice(7);
}
