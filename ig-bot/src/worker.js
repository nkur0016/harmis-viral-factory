/**
 * Harmis / NeuralVortex v4.5 — Unified 24/7 Cloud Multi-Channel YouTube + 5-Account Instagram Launchpad
 * Sub-5-Second (< 1.8s) All-Comment Auto-Reply + Follow-Gated Auto-DM + Always-On AI DM Assistant
 * Runs 100% Free on Cloudflare Workers (`https://neuralvortex-ig-bot.nkur-harmis.workers.dev`) with Zero Laptop Dependency.
 */

const DEFAULT_VAULT = "https://nkur0016.github.io/vault/";

const BUILTIN_PACKS = {
  BUILD: { title: "Free AI Live Website 5-Min Blueprint", link: `${DEFAULT_VAULT}guides/free-ai-website-kit.pdf`, details: "1) Layout prompt in Google AI Studio / Bolt  2) Export HTML/React  3) Free 1-click deploy on Cloudflare / GitHub Pages." },
  VOICE: { title: "Free Open-Source Human AI Voice Studio Kit", link: `${DEFAULT_VAULT}guides/voicestudio-free-kit.pdf`, details: "1) Gemini Flash TTS (Charon) or Sarvam Bulbul  2) Studio EQ (-14 LUFS)  3) Cut on natural breath pauses." },
  NOTES: { title: "Google NotebookLM Interactive Study & Podcast Kit", link: `${DEFAULT_VAULT}guides/notebooklm-study-kit.pdf`, details: "1) Upload PDF/YouTube URL in NotebookLM  2) Generate Mind-Map  3) Create Hindi/English Audio Overview." },
  AGENT: { title: "24/7 Free Autonomous AI Agent Starter Kit", link: `${DEFAULT_VAULT}guides/free-ai-agent-kit.pdf`, details: "1) Gemini free API + GitHub Actions cron  2) Cloudflare Worker webhook  3) Live Telegram delivery." },
  STUDENT: { title: "Rs 1L+ Free Verified Student AI & Dev Stack", link: `${DEFAULT_VAULT}guides/student-free-stack-2026.pdf`, details: "GitHub Student Pack, Copilot Pro, JetBrains, Cloud credits & Gemini workflow prompts." },
  DEEPFAKE: { title: "AI Deepfake & Voice Scam Defense Playbook", link: `${DEFAULT_VAULT}guides/deepfake-heist-defense.pdf`, details: "1) Family safe-word  2) SIM PIN + *#21# forwarding check  3) Never approve unknown screen-share." },
  AI: { title: "25 High-Leverage AI Builder Prompts Playbook", link: `${DEFAULT_VAULT}guides/mirror-prompts-playbook.pdf`, details: "25 copy-paste system prompts for coding, research, and automation." },
  SCAM: { title: "3-Second UPI & Cyber Scam Shield", link: `${DEFAULT_VAULT}guides/upi-scam-shield.pdf`, details: "UPI PIN sirf paise BHEJNE ke liye lagta hai, receive karne ke liye kabhi nahi. Helpline: 1930." },
  SAFE: { title: "AI Voice Clone Scam Shield", link: `${DEFAULT_VAULT}guides/ai-voice-scam-shield.pdf`, details: "Verify urgent money calls by calling back on saved number + asking family safe-word." },
  HACK: { title: "Phone & SIM 3-Lock Security Shield", link: `${DEFAULT_VAULT}guides/phone-sim-shield-2026.pdf`, details: "Enable SIM Lock, Authenticator 2FA, and audit linked devices weekly." },
  GOOGLE: { title: "4 Official FREE Google AI Tools Setup Kit", link: `${DEFAULT_VAULT}guides/google-free-ai-tools-2026.pdf`, details: "1) Google AI Studio  2) NotebookLM  3) Google Labs  4) Open-Source Gemini CLI." },
  CODE: { title: "Claude + Free MCP Servers 2026 Setup Kit", link: `${DEFAULT_VAULT}guides/claude-mcp-free-stack-2026.pdf`, details: "1) modelcontextprotocol.io  2) Paste claude_desktop_config.json  3) Connect Filesystem, GitHub & Fetch at ₹0." },
  DESIGN: { title: "₹25K Agency 3D Motion Websites for ₹0", link: `${DEFAULT_VAULT}guides/free-3d-web-motion-stack-2026.pdf`, details: "1) GSAP + ScrollTrigger  2) Motion Prompt in Google AI Studio  3) Free deploy on Cloudflare Pages." },
  RESEARCH: { title: "10-Hour Deep Research in 2 Min (₹0 Stack)", link: `${DEFAULT_VAULT}guides/perplexity-deepseek-research-kit-2026.pdf`, details: "Combine Perplexity citations + DeepSeek R1 reasoning + NotebookLM synthesis at ₹0." },
  CASE: { title: "Indian Business & Money Case-Study Vault", link: `${DEFAULT_VAULT}`, details: "Verified Indian brand & business model case-study breakdowns + financial checklists." },
  CLIP: { title: "Viral Gaming & Stream Highlights Vault", link: `${DEFAULT_VAULT}`, details: "Top creator highlights, tournament breakdowns & pro setup links." },
  BODY: { title: "Ancient Human Biology & Evolution Vault", link: `${DEFAULT_VAULT}`, details: "Science-backed human body & prehistoric evolution deep-dive notes." },
};

const FIVE_SLOTS = [
  {
    id: "in1",
    name: "NeuralVortex AI",
    yt: "@neuralvortex_ai",
    handle: "neuralvortex_ai",
    keyword: "AI",
    bio: "Free AI Tools • 60-Sec Workflows • Zero SaaS Bill ⚡ Comment keyword on any Reel for Free PDF Guide 👇",
  },
  {
    id: "livecut",
    name: "LiveCut Verdict",
    yt: "@livecutverdict",
    handle: "livecutverdict",
    keyword: "CLIP",
    bio: "Daily Viral Livestream Moments • Instant Verdict 🎮 Gaming & Creator Highlights Daily 🔥",
  },
  {
    id: "in3",
    name: "Paisa Blueprint",
    yt: "@nehalkurve1559",
    handle: "paisablueprintin",
    keyword: "CASE",
    bio: "Indian Brand Secrets • Business Models • Smart Money 🇮🇳 Comment CASE for Breakdown Vault 👇",
  },
  {
    id: "us1",
    name: "Ancient Human Lab",
    yt: "@ancienthumanlab-d6r",
    handle: "ancienthumanlab",
    keyword: "BODY",
    bio: "Prehistoric Biology • Evolution • Ancient Human Secrets 🧬 300,000 Years of Human Engineering",
  },
  {
    id: "in2",
    name: "Cyber Shield India",
    yt: "@cybershield-1",
    handle: "cybershieldin",
    keyword: "SAFE",
    bio: "UPI, AI Voice & Digital Scam Protection in 45 Sec 🛡️ Comment SAFE for Free Shield Kit 👇",
  },
];

export function publicDetailReplies(handle = "neuralvortex_ai") {
  const h = (handle || "neuralvortex_ai").replace(/^@/, "");
  return [
    `DM check karo 📩! Pehle @${h} ko FOLLOW kar lo aur DM mein 'Follow kar liya ✅' button daba do — turant Free PDF + Direct Link khul jayega 🚀`,
    `Inbox check karo 📩! Step 1: @${h} ko FOLLOW karo 👉 Step 2: DM mein button tap karo, turant is video ka PDF guide unlock ho jayega 🔥`,
    `Follow-gated link aapke DM mein bhej diya hai 📩! Pehle @${h} ko FOLLOW kar lena, turant poori detail khul jayegi ✅`,
  ];
}

const SPAM_RE = /(http:\/\/|https:\/\/|www\.|t\.me\/|whatsapp\.com|crypto\s*pump|earn\s*\$|dm\s+me\s+for)/i;
const DETAIL_INTENT_RE = /\b(link|links|detail|details|pdf|guide|kit|prompt|prompts|tool|tools|website|site|app|code|github|repo|source|blueprint|template|step|steps|kaise|konsa|kaunsa|kaha|kahan|bhejo|bhej|send|dm|inbox|share|price|order|buy)\b|(लिंक|डिटेल|डिटेल्स|पीडीएफ|कैसे|कौनसा|भेजो|डीएम)/i;
const QUESTION_RE = /(\?|\b(kaise|kya|kab|kyu|kyun|how|what|why|when|where|can i|chalega|free hai)\b)/i;
const HINDI_RE = /\b(bhai|yaar|mast|sahi|badiya|gajab|kaise|kya|nahi|hai|ho|karo|bhejo|accha|bahut)\b/i;
const CAPTION_KW_RE = /comment\s*[:\-]?\s*["'“”‘’«»]?([A-Z0-9_]{2,16})["'“”‘’«»]?/i;
const URL_RE = /https?:\/\/[^\s<>()"']+/gi;

const MEM_STORE = new Map();

export function normalizeVaultUrl(url) {
  if (!url) return "";
  return String(url)
    .trim()
    .replace(/^https?:\/\/neuralvortex-ai\.github\.io\/(?:vault|guides)\/?/i, DEFAULT_VAULT)
    .replace(/^https?:\/\/nkur0016\.github\.io\/harmis-viral-factory\/?/i, DEFAULT_VAULT);
}

export function isFuzzyKeywordMatch(tok, kw) {
  const a = String(tok || "").toUpperCase(), b = String(kw || "").toUpperCase();
  if (!a || !b || Math.abs(a.length - b.length) > 2 || b.length < 4) return false;
  if (a === b) return true;
  // Handle common human adjacent-letter swaps (e.g. 'BULID' <-> 'BUILD')
  for (let i = 0; i < a.length - 1; i++) {
    const swapped = a.slice(0, i) + a[i + 1] + a[i] + a.slice(i + 2);
    if (swapped === b) return true;
  }
  const dp = Array.from({ length: a.length + 1 }, (_, i) => [i]);
  for (let j = 1; j <= b.length; j++) dp[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      dp[i][j] = a[i - 1] === b[j - 1]
        ? dp[i - 1][j - 1]
        : 1 + Math.min(dp[i - 1][j - 1], dp[i - 1][j], dp[i][j - 1]);
    }
  }
  return dp[a.length][b.length] <= (b.length >= 6 ? 2 : 1);
}

export function viewerWantsGuide(commentText, videoKeyword = "") {
  const raw = String(commentText || "").trim();
  if (!raw) return false;
  const tokens = raw.toUpperCase().match(/[A-Z0-9_]{3,20}/g) || [];
  if (videoKeyword) {
    const escaped = String(videoKeyword).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (new RegExp(`\\b${escaped}\\b`, "i").test(raw)) return true;
    if (tokens.some((t) => isFuzzyKeywordMatch(t, videoKeyword))) return true;
  }
  for (const kw of Object.keys(BUILTIN_PACKS)) {
    if (tokens.some((t) => isFuzzyKeywordMatch(t, kw))) return true;
  }
  return DETAIL_INTENT_RE.test(raw);
}

async function stateGet(env, key) {
  if (env?.STATE && typeof env.STATE.get === "function") return env.STATE.get(key);
  const item = MEM_STORE.get(key);
  if (!item) return null;
  if (Date.now() > item.exp) { MEM_STORE.delete(key); return null; }
  return item.val;
}

async function statePut(env, key, val, ttlSec = 86400 * 30) {
  if (env?.STATE && typeof env.STATE.put === "function") {
    const opts = ttlSec ? { expirationTtl: Math.max(60, ttlSec) } : undefined;
    return env.STATE.put(key, val, opts);
  }
  if (MEM_STORE.size > 3000) MEM_STORE.clear();
  MEM_STORE.set(key, { val, exp: Date.now() + (ttlSec || 86400 * 30) * 1000 });
}

async function getCloudConfig(env) {
  let stored = {};
  try {
    const raw = await stateGet(env, "cloud:config");
    if (raw) stored = JSON.parse(raw);
  } catch {}
  return {
    GEMINI_API_KEY: stored.GEMINI_API_KEY || env.GEMINI_API_KEY || "",
    YOUTUBE_CLIENT_ID: stored.YOUTUBE_CLIENT_ID || env.YOUTUBE_CLIENT_ID || "",
    YOUTUBE_CLIENT_SECRET: stored.YOUTUBE_CLIENT_SECRET || env.YOUTUBE_CLIENT_SECRET || "",
    VERIFY_TOKEN: stored.VERIFY_TOKEN || env.VERIFY_TOKEN || "",
    APP_SECRET: stored.APP_SECRET || env.APP_SECRET || "",
    IG_TOKEN: env.IG_TOKEN || "",
    IG_HANDLE: (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, ""),
    CATALOG_URL: env.CATALOG_URL || `${DEFAULT_VAULT}guides/catalog.json`,
  };
}

function titleTokenOverlap(a, b) {
  const tok = (s) => new Set(String(s || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((w) => w.length > 2));
  const sa = tok(a), sb = tok(b);
  if (!sa.size || !sb.size) return 0;
  let inter = 0;
  for (const w of sa) if (sb.has(w)) inter++;
  return inter / Math.max(sa.size, sb.size);
}

export async function resolveVideoPack(env, { platform = "any", videoId = "", title = "", description = "" } = {}) {
  const combined = `${title || ""}\n${description || ""}`;

  // 1. Explicit KV mapping synced from SQLite / Master Hub receipts
  if (videoId) {
    for (const k of [`vmap:${platform}:${videoId}`, `vmap:any:${videoId}`]) {
      const raw = await stateGet(env, k);
      if (raw) {
        try {
          const m = JSON.parse(raw);
          const lnk = normalizeVaultUrl(m.link || "");
          if (lnk || m.keyword) {
            const bp = BUILTIN_PACKS[String(m.keyword || "").toUpperCase()] || {};
            return {
              hasGuide: Boolean(lnk || bp.link),
              keyword: String(m.keyword || "").toUpperCase(),
              title: m.title || bp.title || title || "Step-by-Step Guide",
              link: lnk || bp.link || "",
              details: m.details || bp.details || "",
            };
          }
        } catch {}
      }
    }
  }

  // 2. Extract CTA keyword + non-social URL directly from THIS video's own title/description
  const kwMatch = combined.match(CAPTION_KW_RE);
  const kw = kwMatch ? kwMatch[1].toUpperCase() : "";
  const urls = (combined.match(URL_RE) || [])
    .map((u) => normalizeVaultUrl(u.replace(/[.,;:!?)]+$/, "")))
    .filter((u) => !/instagram\.com|youtube\.com|youtu\.be/i.test(u));

  if (kw && BUILTIN_PACKS[kw]) {
    const bp = BUILTIN_PACKS[kw];
    return {
      hasGuide: true,
      keyword: kw,
      title: title || bp.title,
      link: urls[0] || bp.link,
      details: bp.details,
    };
  }
  if (urls.length > 0) {
    return {
      hasGuide: true,
      keyword: kw || "GUIDE",
      title: title || "Video Resource Guide",
      link: urls[0],
      details: "",
    };
  }

  // 3. Heuristic match on THIS video's own title/description for core NeuralVortex topics (never from viewer comment!)
  const low = combined.toLowerCase();
  const topicRules = [
    [/live website|website.*5 min|free ai website/, "BUILD"],
    [/voice.*studio|human.*voice.*tts|clone.*voice.*free/, "VOICE"],
    [/notebooklm/, "NOTES"],
    [/autonomous.*agent|24\/7.*agent/, "AGENT"],
    [/student.*pack|github student/, "STUDENT"],
    [/deepfake/, "DEEPFAKE"],
    [/upi.*scam|digital arrest|cyber.*scam/, "SCAM"],
    [/google.*ai.*tools|4.*google.*ai|aistudio\.google/, "GOOGLE"],
    [/mcp.*server|claude.*mcp/, "CODE"],
    [/3d.*motion.*website|gsap.*website/, "DESIGN"],
  ];
  for (const [re, packKey] of topicRules) {
    if (re.test(low) && BUILTIN_PACKS[packKey]) {
      const bp = BUILTIN_PACKS[packKey];
      return { hasGuide: true, keyword: packKey, title: title || bp.title, link: bp.link, details: bp.details };
    }
  }

  // 4. Optional catalog lookup strictly by THIS video's own title overlap (>= 0.65)
  if (title && env?.CATALOG_URL && !String(env.CATALOG_URL).includes("invalid.local")) {
    try {
      let catRaw = await stateGet(env, "cache:catalog_json");
      if (!catRaw) {
        const cr = await fetch(env.CATALOG_URL, { signal: AbortSignal.timeout(2500) });
        if (cr.ok) {
          catRaw = await cr.text();
          await statePut(env, "cache:catalog_json", catRaw, 3600 * 6);
        }
      }
      if (catRaw) {
        const cat = JSON.parse(catRaw);
        let best = null, bestScore = 0;
        for (const e of cat.entries || []) {
          const sc = titleTokenOverlap(title, e.title || "");
          if (sc > bestScore) { bestScore = sc; best = e; }
        }
        if (best && bestScore >= 0.65 && best.primary_url) {
          return {
            hasGuide: true,
            keyword: String(best.cta_keyword || "GUIDE").toUpperCase(),
            title: best.title || title,
            link: normalizeVaultUrl(best.primary_url),
            details: best.details || "",
          };
        }
      }
    } catch {}
  }

  // Strictly no guide for entertainment/gaming/story videos without an actual guide!
  return { hasGuide: false, keyword: "", title: title || "", link: "", details: "" };
}

async function fastSmartReply(commentText, videoInfo, ccfg, maxMs = 1600) {
  if (ccfg.GEMINI_API_KEY) {
    try {
      const r = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${ccfg.GEMINI_API_KEY}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [{
              parts: [{
                text: `Reply to this viewer in 1 short warm sentence (max 16 words, max 1 emoji, match Hinglish/English). Never invent links. Video: ${videoInfo.title || "Tech & Highlights"}. Facts: ${videoInfo.details || ""}. Viewer: ${String(commentText).slice(0, 200)}`,
              }],
            }],
            generationConfig: { maxOutputTokens: 45, temperature: 0.6, thinkingConfig: { thinkingBudget: 0 } },
          }),
          signal: AbortSignal.timeout(maxMs),
        },
      );
      if (r.ok) {
        const d = await r.json();
        const txt = d?.candidates?.[0]?.content?.parts?.[0]?.text?.trim()?.replace(/^"|"$/g, "");
        if (txt && !/https?:\/\//i.test(txt)) return txt.slice(0, 220);
      }
    } catch {}
  }
  const hi = HINDI_RE.test(commentText);
  if (QUESTION_RE.test(commentText)) {
    if (videoInfo.hasGuide && videoInfo.link) {
      return hi ? `Bilkul! Exact guide yahan hai 👉 ${videoInfo.link} 🔥` : `Yes! Full step-by-step guide 👉 ${videoInfo.link} 🔥`;
    }
    if (videoInfo.details) {
      return hi ? `Bilkul! ${videoInfo.details.slice(0, 140)} 🔥` : `Yes! ${videoInfo.details.slice(0, 140)} 🔥`;
    }
    return hi ? "Bohat sahi sawaal! Agle part mein isko detail mein cover karenge 🔥" : "Great question! Covering this in detail in the next drop 🚀";
  }
  return hi
    ? pick(["Bohat shukriya bhai! 🙌 Roz naye videos aa rahe hain, jude raho 🔥", "Dil se shukriya! 🙌 Agla video kis topic par chahiye batana 🚀"])
    : pick(["Appreciate the support! 🙌 New drops coming daily 🔥", "Glad you enjoyed this one! 🚀 Let us know what to cover next."]);
}

function pick(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function followAsk(handle, title) {
  const h = (handle || "neuralvortex_ai").replace(/^@/, "");
  return {
    attachment: {
      type: "template",
      payload: {
        template_type: "generic",
        elements: [{
          title: title ? `🎁 ${String(title).slice(0, 72)}` : "🎁 Is video ki poori details ready hain!",
          subtitle: `Step 1: @${h} ko FOLLOW karo · Step 2: Neeche button tap karo 👇`,
          buttons: [
            { type: "web_url", url: `https://www.instagram.com/${h}/`, title: "Follow karo ➕" },
            { type: "postback", title: "Follow kar liya ✅", payload: "CHECK_FOLLOW" },
          ],
        }],
      },
    },
  };
}

async function resolveIgTokenForId(env, igAccountId) {
  try {
    const raw = await stateGet(env, "cloud:ig_tokens");
    if (raw) {
      const map = JSON.parse(raw);
      for (const item of Object.values(map)) {
        if (item?.token && (!igAccountId || String(item.user_id) === String(igAccountId))) {
          return { token: item.token, handle: item.handle || "neuralvortex_ai", userId: item.user_id };
        }
      }
      const first = Object.values(map)[0];
      if (first?.token) return { token: first.token, handle: first.handle || "neuralvortex_ai", userId: first.user_id };
    }
  } catch {}
  return { token: env.IG_TOKEN || "", handle: (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, ""), userId: "" };
}

export function igGraphHost(token) {
  return String(token || "").trim().startsWith("EAA")
    ? "https://graph.facebook.com"
    : "https://graph.instagram.com";
}

export function normalizeIgPath(token, userId, path) {
  if (String(token || "").trim().startsWith("EAA") && userId && path.startsWith("me/")) {
    return `${userId}/${path.slice(3)}`;
  }
  return path;
}

async function igGraphPost(token, version, path, payload, asJson = false, userId = "") {
  if (!token) return null;
  const host = igGraphHost(token);
  const fullPath = normalizeIgPath(token, userId, path);
  const r = await fetch(`${host}/${version || "v21.0"}/${fullPath}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": asJson ? "application/json" : "application/x-www-form-urlencoded",
    },
    body: asJson ? JSON.stringify(payload) : new URLSearchParams(payload),
    signal: AbortSignal.timeout(4500),
  });
  return r.ok ? r.json() : null;
}

async function igGraphGet(token, version, path, fields, userId = "") {
  if (!token) return null;
  const host = igGraphHost(token);
  const fullPath = normalizeIgPath(token, userId, path);
  const r = await fetch(`${host}/${version || "v21.0"}/${fullPath}?fields=${encodeURIComponent(fields)}`, {
    headers: { Authorization: `Bearer ${token}` },
    signal: AbortSignal.timeout(4000),
  });
  return r.ok ? r.json() : null;
}

async function handleIgComment(v, myId, env, ccfg) {
  if (!v || !v.id || v.from?.id === myId) return false;
  const rawText = String(v.text || "").trim();
  if (!rawText || SPAM_RE.test(rawText)) return false;
  if (await stateGet(env, `ig_c:${v.id}`)) return false;

  const igAuth = await resolveIgTokenForId(env, myId);
  if (!igAuth.token) return false;

  let caption = "";
  const mediaId = v.media?.id || "";
  if (mediaId) {
    const cachedCap = await stateGet(env, `ig_cap:${mediaId}`);
    if (cachedCap !== null) caption = cachedCap;
    else {
      const m = await igGraphGet(igAuth.token, env.GRAPH_VERSION, mediaId, "id,caption", igAuth.userId);
      caption = m?.caption || "";
      await statePut(env, `ig_cap:${mediaId}`, caption, 86400 * 7);
    }
  }
  const titleLine = (caption.split("\n").find((l) => l.trim().length > 4) || "").trim().slice(0, 90);
  const pack = await resolveVideoPack(env, { platform: "instagram", videoId: mediaId, title: titleLine, description: caption });
  const atName = v.from?.username ? `@${v.from.username} ` : "";

  let okAny = false;
  if (pack.hasGuide && pack.link) {
    const [pubRes, dmRes] = await Promise.all([
      igGraphPost(igAuth.token, env.GRAPH_VERSION, `${v.id}/replies`, { message: atName + pick(publicDetailReplies(igAuth.handle)) }, false, igAuth.userId),
      igGraphPost(igAuth.token, env.GRAPH_VERSION, "me/messages", { recipient: { comment_id: v.id }, message: followAsk(igAuth.handle, pack.title) }, true, igAuth.userId),
    ]);
    okAny = Boolean(pubRes || dmRes);
    if (v.from?.id) await statePut(env, `pack:${v.from.id}`, JSON.stringify(pack), 86400 * 7);
  } else {
    const smart = await fastSmartReply(rawText, pack, ccfg, 1600);
    const pubRes = await igGraphPost(igAuth.token, env.GRAPH_VERSION, `${v.id}/replies`, { message: (atName + smart).trim() }, false, igAuth.userId);
    okAny = Boolean(pubRes);
  }
  if (okAny) {
    await statePut(env, `ig_c:${v.id}`, "1", 86400 * 21);
  }
  return okAny;
}

async function handleIgPostback(igsid, payload, myId, env) {
  if (payload !== "CHECK_FOLLOW") return;
  const igAuth = await resolveIgTokenForId(env, myId);
  if (!igAuth.token) return;
  const prof = await igGraphGet(igAuth.token, env.GRAPH_VERSION, igsid, "username,is_user_follow_business", igAuth.userId);
  let pack = { title: "Verified Free AI & Tech Vault", link: DEFAULT_VAULT, details: "" };
  const saved = await stateGet(env, `pack:${igsid}`);
  if (saved) { try { pack = { ...pack, ...JSON.parse(saved) }; } catch {} }
  pack.link = normalizeVaultUrl(pack.link) || DEFAULT_VAULT;

  const retryKey = `retry:${igsid}`;
  const retried = await stateGet(env, retryKey);
  if (prof?.is_user_follow_business || (prof && prof.is_user_follow_business === undefined && retried)) {
    const detailLine = pack.details ? `\n\n📌 Steps:\n${pack.details}` : "";
    await igGraphPost(igAuth.token, env.GRAPH_VERSION, "me/messages", {
      recipient: { id: igsid },
      message: {
        text: `Thanks for following ${prof?.username ? "@" + prof.username : ""} 🙌\n\n🎁 ${pack.title}${detailLine}\n\n🔗 Direct PDF / Link:\n${pack.link}\n\nKoi bhi step puchna ho toh yahin DM mein likh do 🚀`,
      },
    }, true, igAuth.userId);
  } else {
    await statePut(env, retryKey, "1", 3600);
    await igGraphPost(igAuth.token, env.GRAPH_VERSION, "me/messages", {
      recipient: { id: igsid },
      message: followAsk(igAuth.handle, pack.title),
    }, true, igAuth.userId);
  }
}

async function handleIgText(igsid, text, myId, env, ccfg) {
  const raw = String(text || "").trim();
  if (!raw) return;
  const up = raw.toUpperCase();
  if (["DONE", "FOLLOWED", "HO GAYA", "KAR DIYA", "KAR LIYA"].some((k) => up.includes(k))) {
    return handleIgPostback(igsid, "CHECK_FOLLOW", myId, env);
  }
  const igAuth = await resolveIgTokenForId(env, myId);
  if (!igAuth.token) return;

  const tokens = up.match(/[A-Z0-9_]{3,20}/g) || [];
  const matchedKey = Object.keys(BUILTIN_PACKS).find(
    (k) => new RegExp(`\\b${k}\\b`).test(up) || tokens.some((t) => isFuzzyKeywordMatch(t, k)),
  );
  if (matchedKey) {
    const bp = BUILTIN_PACKS[matchedKey];
    await statePut(env, `pack:${igsid}`, JSON.stringify(bp), 86400 * 7);
    return igGraphPost(igAuth.token, env.GRAPH_VERSION, "me/messages", {
      recipient: { id: igsid },
      message: followAsk(igAuth.handle, bp.title),
    }, true, igAuth.userId);
  }

  // Always-On AI DM Assistant for any technical/general follow-up question
  let savedPack = {};
  const saved = await stateGet(env, `pack:${igsid}`);
  if (saved) { try { savedPack = JSON.parse(saved); } catch {} }
  const replyText = await fastSmartReply(raw, { hasGuide: Boolean(savedPack.link), title: savedPack.title || "AI & Tech Support", link: normalizeVaultUrl(savedPack.link), details: savedPack.details || "" }, ccfg, 2200);
  await igGraphPost(igAuth.token, env.GRAPH_VERSION, "me/messages", {
    recipient: { id: igsid },
    message: { text: replyText },
  }, true, igAuth.userId);
}

async function getYoutubeAccessToken(tokObj, ccfg) {
  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: tokObj.client_id || ccfg.YOUTUBE_CLIENT_ID,
      client_secret: tokObj.client_secret || ccfg.YOUTUBE_CLIENT_SECRET,
      refresh_token: tokObj.refresh_token,
      grant_type: "refresh_token",
    }),
    signal: AbortSignal.timeout(8000),
  });
  if (!r.ok) return null;
  const d = await r.json();
  return d.access_token || null;
}

async function sweepSingleYoutubeChannel(label, tokObj, env, ccfg) {
  const stats = { label, checked_videos: 0, starters: 0, replies: 0 };
  const accessToken = await getYoutubeAccessToken(tokObj, ccfg);
  if (!accessToken) return stats;
  const authHdr = { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" };

  // 1. Discover channel ID & uploads playlist (cached 6h in KV)
  let chMetaRaw = await stateGet(env, `yt_ch:${label}`);
  let chMeta = null;
  if (chMetaRaw) { try { chMeta = JSON.parse(chMetaRaw); } catch {} }
  if (!chMeta?.channelId || !chMeta?.uploadsId) {
    const cr = await fetch("https://www.googleapis.com/youtube/v3/channels?part=id,contentDetails,snippet&mine=true", { headers: authHdr, signal: AbortSignal.timeout(8000) });
    if (!cr.ok) return stats;
    const cd = await cr.json();
    const item = cd.items?.[0];
    if (!item) return stats;
    chMeta = {
      channelId: item.id,
      title: item.snippet?.title || label,
      uploadsId: item.contentDetails?.relatedPlaylists?.uploads || "",
    };
    await statePut(env, `yt_ch:${label}`, JSON.stringify(chMeta), 3600 * 6);
  }

  // 2. Check recent uploads for missing starter top-level comment (public videos only)
  if (chMeta.uploadsId) {
    const pr = await fetch(`https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails,snippet,status&playlistId=${encodeURIComponent(chMeta.uploadsId)}&maxResults=6`, { headers: authHdr, signal: AbortSignal.timeout(8000) });
    if (pr.ok) {
      const pd = await pr.json();
      for (const it of pd.items || []) {
        const vid = it.contentDetails?.videoId;
        const priv = it.status?.privacyStatus;
        if (!vid || priv !== "public") continue;
        stats.checked_videos++;
        if (await stateGet(env, `yt_starter:${vid}`)) continue;

        // Check if channel already posted a top-level comment on this video
        const tr = await fetch(`https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId=${encodeURIComponent(vid)}&maxResults=20&textFormat=plainText`, { headers: authHdr, signal: AbortSignal.timeout(8000) });
        if (!tr.ok) continue;
        const td = await tr.json();
        const alreadyHasMine = (td.items || []).some((th) => th.snippet?.topLevelComment?.snippet?.authorChannelId?.value === chMeta.channelId);
        if (alreadyHasMine) {
          await statePut(env, `yt_starter:${vid}`, "existing", 86400 * 60);
          continue;
        }

        const vTitle = it.snippet?.title || "";
        const vDesc = it.snippet?.description || "";
        const pack = await resolveVideoPack(env, { platform: "youtube", videoId: vid, title: vTitle, description: vDesc });
        const starterText = (pack.hasGuide && pack.link)
          ? `🎁 ${pack.title} — Direct Free PDF & Official Links 👉 ${pack.link}\n🔥 Comment "${pack.keyword || "GUIDE"}" agar koi step puchna ho, aur Subscribe zaroor kar lena!`
          : `🔥 Is moment ko 1–10 rate karo! Roz naye high-impact videos ke liye Subscribe zaroor kar lena 🚀`;

        const postR = await fetch("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet", {
          method: "POST",
          headers: authHdr,
          body: JSON.stringify({ snippet: { videoId: vid, topLevelComment: { snippet: { textOriginal: starterText } } } }),
          signal: AbortSignal.timeout(8000),
        });
        if (postR.ok) {
          stats.starters++;
          await statePut(env, `yt_starter:${vid}`, "posted", 86400 * 60);
        }
      }
    }
  }

  // 3. Sweep all recent comment threads across the entire channel & reply to unanswered viewer comments
  const thrResp = await fetch(`https://www.googleapis.com/youtube/v3/commentThreads?part=snippet,replies&allThreadsRelatedToChannelId=${encodeURIComponent(chMeta.channelId)}&maxResults=25&textFormat=plainText`, { headers: authHdr, signal: AbortSignal.timeout(8000) });
  if (thrResp.ok) {
    const thrData = await thrResp.json();
    for (const th of thrData.items || []) {
      const top = th.snippet?.topLevelComment;
      const topSn = top?.snippet;
      if (!top?.id || !topSn) continue;
      if (topSn.authorChannelId?.value === chMeta.channelId) continue;
      if (await stateGet(env, `yt_rep:${top.id}`)) continue;

      const existingReplies = th.replies?.comments || [];
      if (existingReplies.some((rc) => rc.snippet?.authorChannelId?.value === chMeta.channelId)) {
        await statePut(env, `yt_rep:${top.id}`, "existing", 86400 * 60);
        continue;
      }

      const rawText = String(topSn.textDisplay || "").trim();
      if (!rawText || SPAM_RE.test(rawText)) {
        await statePut(env, `yt_rep:${top.id}`, "skip", 86400 * 30);
        continue;
      }

      const vid = th.snippet?.videoId || topSn.videoId || "";
      let vMeta = { title: "", description: "" };
      if (vid) {
        const cachedVm = await stateGet(env, `yt_vmeta:${vid}`);
        if (cachedVm) { try { vMeta = JSON.parse(cachedVm); } catch {} }
        else {
          const vr = await fetch(`https://www.googleapis.com/youtube/v3/videos?part=snippet&id=${encodeURIComponent(vid)}`, { headers: authHdr, signal: AbortSignal.timeout(6000) });
          if (vr.ok) {
            const vd = await vr.json();
            const sn = vd.items?.[0]?.snippet;
            if (sn) {
              vMeta = { title: sn.title || "", description: sn.description || "" };
              await statePut(env, `yt_vmeta:${vid}`, JSON.stringify(vMeta), 86400 * 14);
            }
          }
        }
      }

      const pack = await resolveVideoPack(env, { platform: "youtube", videoId: vid, title: vMeta.title, description: vMeta.description });
      const wants = viewerWantsGuide(rawText, pack.keyword);
      let replyMsg = "";
      if (wants && pack.hasGuide && pack.link) {
        const cleanDetail = pack.details ? ` (${pack.details.replace(/\s+/g, " ").slice(0, 85)})` : "";
        replyMsg = `Ye rahi is video ki exact detail${cleanDetail} 👉 ${pack.link} 🔥 Subscribe zaroor kar lena!`;
        if (replyMsg.length > 275) replyMsg = `Ye rahi is video ki exact Free PDF Guide & steps 👉 ${pack.link} 🔥 Subscribe zaroor kar lena!`;
      } else {
        replyMsg = await fastSmartReply(rawText, pack, ccfg, 2000);
      }

      const rr = await fetch("https://www.googleapis.com/youtube/v3/comments?part=snippet", {
        method: "POST",
        headers: authHdr,
        body: JSON.stringify({ snippet: { parentId: top.id, textOriginal: replyMsg } }),
        signal: AbortSignal.timeout(8000),
      });
      if (rr.ok) {
        stats.replies++;
        await statePut(env, `yt_rep:${top.id}`, "replied", 86400 * 60);
      }
    }
  }
  return stats;
}

async function sweepInstagramPolling(env, ccfg) {
  const out = { accounts: 0, checked_media: 0, replies: 0 };
  let igMap = {};
  try {
    const raw = await stateGet(env, "cloud:ig_tokens");
    if (raw) igMap = JSON.parse(raw);
  } catch {}
  if (!Object.keys(igMap).length && env.IG_TOKEN) {
    igMap.default = {
      label: "default",
      token: env.IG_TOKEN,
      user_id: env.IG_USER_ID || "",
      handle: (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, ""),
    };
  }
  for (const [label, acc] of Object.entries(igMap)) {
    if (!acc?.token) continue;
    out.accounts++;

    // Weekly 60-day IG long-lived token auto-refresh
    const refKey = `ig_refreshed:${label}`;
    if (String(acc.token).startsWith("IG") && !(await stateGet(env, refKey))) {
      try {
        const rf = await fetch(`https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=${encodeURIComponent(acc.token)}`, { signal: AbortSignal.timeout(6000) });
        if (rf.ok) {
          const rd = await rf.json();
          if (rd.access_token) {
            igMap[label].token = rd.access_token;
            await statePut(env, "cloud:ig_tokens", JSON.stringify(igMap), 86400 * 90);
          }
        }
        await statePut(env, refKey, "1", 86400 * 7);
      } catch {}
    }

    const mediaList = await igGraphGet(acc.token, env.GRAPH_VERSION, "me/media", "id,caption,timestamp", acc.user_id);
    for (const m of (mediaList?.data || []).slice(0, 6)) {
      out.checked_media++;
      await statePut(env, `ig_cap:${m.id}`, m.caption || "", 86400 * 7);
      const comms = await igGraphGet(acc.token, env.GRAPH_VERSION, `${m.id}/comments`, "id,text,username,from", acc.user_id);
      for (const c of comms?.data || []) {
        const did = await handleIgComment({ id: c.id, text: c.text, from: c.from || { username: c.username }, media: { id: m.id } }, acc.user_id, env, ccfg);
        if (did) out.replies++;
      }
    }
  }
  return out;
}

async function discoverIgAccountFromToken(rawToken, explicitUserId = "", fallbackHandle = "neuralvortex_ai") {
  const token = String(rawToken || "").trim();
  let userId = String(explicitUserId || "").trim();
  let handle = String(fallbackHandle || "neuralvortex_ai").replace(/^@/, "");
  let effectiveToken = token;

  if (token.startsWith("EAA")) {
    // 1. Try Facebook Pages -> linked instagram_business_account
    try {
      const pr = await fetch(`https://graph.facebook.com/v21.0/me/accounts?fields=id,name,access_token,instagram_business_account{id,username}`, {
        headers: { Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(6000),
      });
      if (pr.ok) {
        const pd = await pr.json();
        for (const pg of pd.data || []) {
          if (pg.instagram_business_account?.id) {
            userId = userId || pg.instagram_business_account.id;
            handle = pg.instagram_business_account.username || handle;
            if (pg.access_token) effectiveToken = pg.access_token;
            break;
          }
        }
      }
    } catch {}
    if (userId) {
      try {
        const ir = await fetch(`https://graph.facebook.com/v21.0/${encodeURIComponent(userId)}?fields=id,username`, {
          headers: { Authorization: `Bearer ${effectiveToken}` },
          signal: AbortSignal.timeout(5000),
        });
        if (ir.ok) {
          const idata = await ir.json();
          handle = idata.username || handle;
        }
      } catch {}
    }
  } else {
    try {
      const ir = await fetch(`https://graph.instagram.com/v21.0/me?fields=user_id,id,username`, {
        headers: { Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(6000),
      });
      if (ir.ok) {
        const idata = await ir.json();
        userId = userId || String(idata.user_id || idata.id || "");
        handle = idata.username || handle;
      }
    } catch {}
  }
  return { token: effectiveToken, user_id: userId, handle };
}

function escHtml(v) {
  return String(v || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderSetupHtml(ytCnt, igMap, verifyTok, webhookUrl) {
  const safeMap = igMap && typeof igMap === "object" ? igMap : {};
  const igCnt = Object.keys(safeMap).length;
  const slotCards = FIVE_SLOTS.map((slot) => {
    const existing = safeMap[slot.id];
    const isConn = Boolean(existing?.token);
    const liveHandle = existing?.handle ? `@${String(existing.handle).replace(/^@/, "")}` : `@${slot.handle}`;
    const badgeHtml = isConn
      ? `<span class="badge ok">CONNECTED (${escHtml(liveHandle)})</span>`
      : `<span class="badge warn">NOT CONNECTED</span>`;
    return `
<div class="card">
  <div class="row-top">
    <div>
      <strong style="font-size:15px">${escHtml(slot.name)}</strong> <span class="tag">${escHtml(slot.id.toUpperCase())}</span><br>
      <span style="font-size:12px;color:#94a3b8">YT: ${escHtml(slot.yt)} · Target IG: @${escHtml(slot.handle)} · Keyword: <code>${escHtml(slot.keyword)}</code></span>
    </div>
    ${badgeHtml}
  </div>
  <div class="btn-row">
    <button type="button" class="btn-sec" onclick="copyText('${escHtml(slot.handle)}', this)">Copy Handle</button>
    <button type="button" class="btn-sec" onclick="copyText(${escHtml(JSON.stringify(slot.bio))}, this)">Copy Bio</button>
    <a class="btn-link" href="https://www.instagram.com/accounts/emailsignup/" target="_blank" rel="noopener">1. Create IG Account &nearr;</a>
    <a class="btn-link" href="https://developers.facebook.com/apps/" target="_blank" rel="noopener">2. Get Meta Token &nearr;</a>
  </div>
  <form class="slot-form" data-slot="${escHtml(slot.id)}" data-handle="${escHtml(slot.handle)}">
    <input name="token" type="password" placeholder="Paste ${escHtml(slot.id.toUpperCase())} Meta/IG Token (IG... or EAA...)" required>
    <input name="user_id" placeholder="Optional IG User ID (auto-detected if blank)">
    <button type="submit">Connect ${escHtml(slot.id.toUpperCase())} 24/7 &rarr;</button>
  </form>
  <pre class="slot-out"></pre>
</div>`;
  }).join("");

  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Harmis 24/7 YT + 5-Account IG Auto-DM Launchpad (v4.5)</title>
<style>
body{font-family:system-ui,-apple-system,sans-serif;background:#0b1020;color:#f8fafc;max-width:740px;margin:24px auto;padding:0 16px;line-height:1.5}
.card{background:#131b33;border:1px solid #2dd4bf44;border-radius:14px;padding:18px;margin-bottom:14px}
h1{font-size:19px;margin:0 0 8px;color:#5eead4}
.badge{display:inline-block;padding:4px 10px;border-radius:99px;font-size:11px;font-weight:700;margin-right:6px}
.tag{background:#1e293b;color:#93c5fd;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:700}
.ok{background:#065f46;color:#6ee7b7}.warn{background:#7c2d12;color:#fdba74}
.row-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.btn-row{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.btn-sec,.btn-link{background:#1e293b;color:#e2e8f0;border:1px solid #334155;padding:6px 10px;border-radius:8px;font-size:12px;font-weight:600;text-decoration:none;cursor:pointer;width:auto;margin:0}
.btn-link{color:#5eead4;border-color:#0f766e}
input,button{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:9px;border:1px solid #334155;margin-top:8px;font-size:13px}
input{background:#0f172a;color:#fff}
button{background:#14b8a6;color:#042f2e;font-weight:800;border:0;cursor:pointer;margin-top:10px}
code{background:#0f172a;padding:2px 6px;border-radius:5px;color:#93c5fd;word-break:break-all}
.slot-out{margin-top:8px;font-size:12px;color:#a7f3d0;white-space:pre-wrap}
</style></head><body>
<div class="card">
  <h1>⚡ 24/7 YouTube + 5-Account Instagram Auto-Reply &amp; Follow-Gated DM (v4.5)</h1>
  <div>
    <span class="badge ok">YouTube Live: ${ytCnt}/5 Synced</span>
    <span class="badge ${igCnt >= 5 ? "ok" : "warn"}">Instagram Live: ${igCnt}/5 Connected</span>
  </div>
  <p style="font-size:12px;color:#cbd5e1;margin-top:10px">
    <b>Meta Webhook URL:</b> <code>${escHtml(webhookUrl)}</code><br>
    <b>Verify Token:</b> <code>${escHtml(verifyTok || "Set via sync")}</code><br>
    <b>Local Alternative:</b> <a href="http://localhost:8765/" style="color:#5eead4">http://localhost:8765/</a> connects slots without entering an Admin Key.
  </p>
  <label style="font-size:12px;font-weight:700;color:#5eead4">Shared Admin / Setup Key (from local <code>secrets/ig_bot_sync.key</code>):</label>
  <input id="admin-key" type="password" placeholder="Paste Admin / Setup Key once for all 5 slots">
</div>
${slotCards}
<script>
function copyText(txt, btn) {
  navigator.clipboard?.writeText(txt).then(() => {
    const old = btn.textContent;
    btn.textContent = 'Copied ✓';
    setTimeout(() => btn.textContent = old, 1400);
  }).catch(() => {});
}
document.querySelectorAll('.slot-form').forEach((form) => {
  form.onsubmit = async (e) => {
    e.preventDefault();
    const key = document.getElementById('admin-key').value.trim();
    const out = form.parentElement.querySelector('.slot-out');
    if (!key) { out.textContent = 'Enter shared Admin / Setup Key above first.'; return; }
    const fd = new FormData(form);
    out.textContent = 'Connecting ' + form.dataset.slot.toUpperCase() + ' & running live sweep...';
    const r = await fetch('/api/connect-ig', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-admin-key': key },
      body: JSON.stringify({
        label: form.dataset.slot,
        token: fd.get('token'),
        user_id: fd.get('user_id'),
        handle: form.dataset.handle,
      }),
    });
    out.textContent = JSON.stringify(await r.json(), null, 2);
  };
});
</script></body></html>`;
}

async function runCronSweep(env) {
  const ccfg = await getCloudConfig(env);
  let ytMap = {};
  try {
    const raw = await stateGet(env, "cloud:yt_tokens");
    if (raw) ytMap = JSON.parse(raw);
  } catch {}

  const ytResults = await Promise.allSettled(
    Object.entries(ytMap).map(([label, tokObj]) => sweepSingleYoutubeChannel(label, tokObj, env, ccfg)),
  );
  const ytSummary = ytResults.map((r) => (r.status === "fulfilled" ? r.value : { error: String(r.reason) }));
  const igSummary = await sweepInstagramPolling(env, ccfg);

  const receipt = {
    ok: true,
    ran_at: new Date().toISOString(),
    youtube: ytSummary,
    instagram: igSummary,
  };
  await statePut(env, "cloud:last_sweep", JSON.stringify(receipt), 86400 * 7);
  return receipt;
}

async function validSignature(raw, header, secret) {
  if (!secret) return true;
  if (!header?.startsWith("sha256=")) return false;
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(raw));
  const hex = [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return hex === header.slice(7);
}

async function checkAdminAuth(req, env) {
  const supplied = (req.headers.get("x-admin-key") || "").trim();
  if (!supplied) return false;
  const stored = await stateGet(env, "cfg:ADMIN_KEY");
  if (stored && supplied === stored) return true;
  if (env.ADMIN_KEY && supplied === env.ADMIN_KEY) return true;
  return false;
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const ccfg = await getCloudConfig(env);

    if (req.method === "GET") {
      if (url.searchParams.get("hub.mode") === "subscribe") {
        const vt = url.searchParams.get("hub.verify_token");
        if (vt && (vt === ccfg.VERIFY_TOKEN || vt === env.VERIFY_TOKEN)) {
          return new Response(url.searchParams.get("hub.challenge"), { status: 200 });
        }
        return new Response("invalid verify_token", { status: 403 });
      }
      let ytCnt = 0, igMap = {}, lastSweep = null;
      try { ytCnt = Object.keys(JSON.parse((await stateGet(env, "cloud:yt_tokens")) || "{}")).length; } catch {}
      try { igMap = JSON.parse((await stateGet(env, "cloud:ig_tokens")) || "{}"); } catch {}
      if (!Object.keys(igMap).length && env.IG_TOKEN) {
        igMap = { default: { label: "default", user_id: env.IG_USER_ID || "", handle: (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, ""), token: env.IG_TOKEN } };
      }
      const igAccounts = Object.values(igMap).map((a) => ({ label: a.label || "", handle: a.handle || "", user_id: a.user_id || "" }));
      if (url.pathname === "/setup") {
        return new Response(renderSetupHtml(ytCnt, igMap, ccfg.VERIFY_TOKEN, `${url.origin}/`), {
          headers: { "Content-Type": "text/html; charset=utf-8" },
        });
      }
      try { lastSweep = JSON.parse((await stateGet(env, "cloud:last_sweep")) || "null"); } catch {}
      return Response.json({
        ok: true,
        service: "Harmis 24/7 Cloud YT+IG <5s Auto-Reply + Follow-Gated DM v4.5",
        kv: Boolean(env.STATE),
        sla: "<5000ms",
        vault: DEFAULT_VAULT,
        setup_url: `${url.origin}/setup`,
        yt_channels_synced: ytCnt,
        ig_accounts_synced: igAccounts.length,
        ig_accounts: igAccounts,
        last_sweep: lastSweep,
      });
    }

    if (req.method === "POST" && url.pathname === "/api/connect-ig") {
      if (!(await checkAdminAuth(req, env))) {
        return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
      }
      const body = await req.json().catch(() => ({}));
      if (!body.token) return Response.json({ ok: false, error: "missing_token" }, { status: 400 });
      const info = await discoverIgAccountFromToken(body.token, body.user_id, body.handle);
      let igMap = {};
      try { igMap = JSON.parse((await stateGet(env, "cloud:ig_tokens")) || "{}"); } catch {}
      const label = String(body.label || "in1").trim().toLowerCase() || "in1";
      igMap[label] = { label, token: info.token, user_id: info.user_id, handle: info.handle };
      await statePut(env, "cloud:ig_tokens", JSON.stringify(igMap), 86400 * 90);
      const sweep = await runCronSweep(env);
      return Response.json({ ok: true, ig_accounts_synced: Object.keys(igMap).length, connected: { label, user_id: info.user_id, handle: info.handle }, sweep });
    }

    if (req.method === "POST" && url.pathname === "/api/bootstrap-key") {
      const body = await req.json().catch(() => ({}));
      const expectedNonce = await stateGet(env, "cfg:BOOTSTRAP_NONCE");
      const existing = await stateGet(env, "cfg:ADMIN_KEY");
      const nonceOk = Boolean(expectedNonce && body.nonce && body.nonce === expectedNonce);
      if (existing && !nonceOk && body.current_admin_key !== existing) {
        return Response.json({ ok: false, error: "already_bootstrapped" }, { status: 403 });
      }
      if (!body.new_admin_key || String(body.new_admin_key).length < 16) {
        return Response.json({ ok: false, error: "invalid_key" }, { status: 400 });
      }
      await statePut(env, "cfg:ADMIN_KEY", String(body.new_admin_key), 0);
      if (nonceOk && env?.STATE?.delete) await env.STATE.delete("cfg:BOOTSTRAP_NONCE");
      return Response.json({ ok: true });
    }

    if (req.method === "POST" && url.pathname === "/api/sync-tokens") {
      if (!(await checkAdminAuth(req, env))) {
        return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
      }
      const body = await req.json().catch(() => ({}));
      if (body.config) await statePut(env, "cloud:config", JSON.stringify(body.config), 86400 * 90);
      if (body.youtube_tokens) await statePut(env, "cloud:yt_tokens", JSON.stringify(body.youtube_tokens), 86400 * 90);
      let existingIg = {};
      try { existingIg = JSON.parse((await stateGet(env, "cloud:ig_tokens")) || "{}"); } catch {}
      if (body.instagram_tokens && Object.keys(body.instagram_tokens).length > 0) {
        existingIg = { ...existingIg, ...body.instagram_tokens };
        await statePut(env, "cloud:ig_tokens", JSON.stringify(existingIg), 86400 * 90);
      }
      let mapped = 0;
      for (const m of body.video_mappings || []) {
        if (m?.video_id) {
          const plat = m.platform || "any";
          await statePut(env, `vmap:${plat}:${m.video_id}`, JSON.stringify(m), 86400 * 90);
          await statePut(env, `vmap:any:${m.video_id}`, JSON.stringify(m), 86400 * 90);
          mapped++;
        }
      }
      return Response.json({
        ok: true,
        yt_channels: Object.keys(body.youtube_tokens || {}).length,
        ig_accounts: Object.keys(existingIg).length,
        video_mappings_saved: mapped,
      });
    }

    if (req.method === "POST" && url.pathname === "/api/run-now") {
      if (!(await checkAdminAuth(req, env))) {
        return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
      }
      const res = await runCronSweep(env);
      return Response.json(res);
    }

    if (url.pathname === "/api/ig-gate-state") {
      if (!(await checkAdminAuth(req, env))) {
        return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
      }
      if (req.method === "GET") {
        let st = {};
        try { st = JSON.parse((await stateGet(env, "cloud:ig_gate_state")) || "{}"); } catch {}
        return Response.json({ ok: true, state: st });
      }
      if (req.method === "POST") {
        const body = await req.json().catch(() => ({}));
        await statePut(env, "cloud:ig_gate_state", JSON.stringify(body.state || {}), 86400 * 90);
        return Response.json({ ok: true });
      }
    }

    if (req.method !== "POST") return new Response("ok");

    // Meta Instagram Webhook (<5s Edge SLA)
    const raw = await req.text();
    if (!(await validSignature(raw, req.headers.get("x-hub-signature-256"), ccfg.APP_SECRET))) {
      return new Response("bad signature", { status: 401 });
    }
    const body = JSON.parse(raw || "{}");
    ctx.waitUntil((async () => {
      const tasks = [];
      for (const entry of body.entry || []) {
        const myId = entry.id;
        for (const ch of entry.changes || []) {
          if (ch.field === "comments" || ch.field === "live_comments") {
            tasks.push(handleIgComment(ch.value, myId, env, ccfg));
          }
        }
        for (const m of entry.messaging || []) {
          if (m.sender?.id === myId) continue;
          if (m.postback?.payload) tasks.push(handleIgPostback(m.sender.id, m.postback.payload, myId, env));
          else if (m.message?.quick_reply?.payload) tasks.push(handleIgPostback(m.sender.id, m.message.quick_reply.payload, myId, env));
          else if (m.message?.text && !m.message.is_echo) tasks.push(handleIgText(m.sender.id, m.message.text, myId, env, ccfg));
        }
      }
      await Promise.allSettled(tasks);
    })());
    return new Response("EVENT_RECEIVED", { status: 200 });
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(runCronSweep(env));
  },
};
