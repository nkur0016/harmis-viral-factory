/**
 * Harmis / NeuralVortex v4.0 — Unified 24/7 Cloud Auto-Comment + Follow-Gated Auto-DM + DM AI Assistant
 *
 * Runs 100% on Cloudflare Workers Free Tier (HTTP Webhooks + 2-Minute Cron Trigger every 2 mins)
 * with zero laptop dependency and ₹0 cost:
 *  1. Instagram <1s Meta Webhook (`POST /`) + 2-Min Graph API Cron Polling fallback
 *  2. Follow-First Public Reply + Follow-Gated Private Reply DM (auto-falls back cleanly if Meta blocks templates on comment_id)
 *  3. 24/7 Smart DM Inbox Assistant (unlocks exact video PDF after `is_user_follow_business` check + Gemini Q&A in DMs)
 *  4. YouTube 2-Min Multi-Channel Auto-Reply + Newly-Public Starter CTA Comment Engine
 *  5. Strict Per-Video Context Resolver (never sends a wrong/mismatched comment or broken link)
 */

const VAULT_BASE = "https://nkur0016.github.io/vault/";
const LEGACY_VAULT_RE = /https?:\/\/(?:neuralvortex-ai\.github\.io\/(?:vault|guides)|nkur0016\.github\.io\/harmis-viral-factory)\/?/gi;

const SPAM_RE = /(https?:\/\/|www\.|t\.me\/|wa\.me\/|whatsapp\.com|crypto\s*pump|earn\s*\$|forex|dm\s+me\s+for|telegram\s*@)/i;
const DETAIL_INTENT_RE = /\b(link|links|detail|details|pdf|guide|kit|prompt|prompts|tool|tools|website|site|app|code|github|repo|source|blueprint|template|step|steps|kaise|konsa|kaunsa|kaha|kahan|bhejo|bhej|send|dm|inbox|share|build|voice|notes|agent|student|google|deepfake|oracle|yuva|android|scam|safe|hack)\b|(लिंक|डिटेल|डिटेल्स|पीडीएफ|कैसे|कौनसा|भेजो|डीएम)/i;
const CAPTION_KW_RE = /comment\s*[:\-]?\s*["'“”‘’«»]?([A-Z0-9_]{2,16})["'“”‘’«»]?/i;
const URL_RE = /https?:\/\/[^\s<>()"']+/gi;

export const BUILTIN_PACKS = {
  BUILD: {
    keyword: "BUILD",
    title: "Free AI Live Website 5-Min Blueprint (PDF)",
    link: `${VAULT_BASE}guides/free-ai-website-kit.pdf`,
    details: "1) Prompt layout in Google AI Studio / Bolt  2) Export clean HTML/React  3) Free 1-click live deploy on Cloudflare Pages / GitHub Pages.",
  },
  VOICE: {
    keyword: "VOICE",
    title: "Free Open-Source Human AI Voice Studio Kit (PDF)",
    link: `${VAULT_BASE}guides/voicestudio-free-kit.pdf`,
    details: "1) Use Gemini Flash TTS (Charon) or Sarvam Bulbul  2) Apply studio EQ (-14 LUFS)  3) Snap cuts to natural breath pauses.",
  },
  NOTES: {
    keyword: "NOTES",
    title: "Google NotebookLM Interactive Podcast & Mind-Map Kit (PDF)",
    link: `${VAULT_BASE}guides/notebooklm-study-kit.pdf`,
    details: "1) Upload PDF/YouTube URL in NotebookLM  2) Generate Mind-Map + Study Guide  3) Create interactive Hindi/English Audio Overview.",
  },
  AGENT: {
    keyword: "AGENT",
    title: "24/7 Free Autonomous AI Agent Starter Kit (PDF)",
    link: `${VAULT_BASE}guides/free-ai-agent-kit.pdf`,
    details: "1) Connect Gemini free API + Cloudflare/GitHub cron  2) Wire webhook  3) Receive live outputs on Telegram.",
  },
  STUDENT: {
    keyword: "STUDENT",
    title: "₹1,00,000+ Free Verified Student AI & Dev Stack (PDF)",
    link: `${VAULT_BASE}guides/student-free-stack-2026.pdf`,
    details: "Includes GitHub Student Developer Pack, Copilot Pro, JetBrains, Cloud credits & Gemini workflow prompts.",
  },
  GOOGLE: {
    keyword: "GOOGLE",
    title: "4 Official FREE Google AI Tools Setup Kit (PDF)",
    link: `${VAULT_BASE}guides/google-free-ai-tools-2026.pdf`,
    details: "1) Google AI Studio (aistudio.google.com)  2) NotebookLM  3) Google Labs  4) Open-Source Gemini CLI.",
  },
  DEEPFAKE: {
    keyword: "DEEPFAKE",
    title: "AI Deepfake & Voice Scam Defense Playbook (PDF)",
    link: `${VAULT_BASE}guides/deepfake-heist-defense.pdf`,
    details: "1) Family secret safe-word  2) SIM PIN + call-forwarding check (*#21#)  3) Never approve unknown screen-share.",
  },
  AI: {
    keyword: "AI",
    title: "25 High-Leverage AI Builder Prompts Playbook (PDF)",
    link: `${VAULT_BASE}guides/mirror-prompts-playbook.pdf`,
    details: "25 copy-paste system prompts for coding, research, automation, and content workflows.",
  },
  SCAM: {
    keyword: "SCAM",
    title: "3-Second UPI & Cyber Scam Shield (PDF)",
    link: `${VAULT_BASE}guides/upi-scam-shield.pdf`,
    details: "UPI PIN sirf paise BHEJNE ke liye lagta hai, receive karne ke liye kabhi nahi. Cyber Helpline: 1930.",
  },
  SAFE: {
    keyword: "SAFE",
    title: "AI Voice Clone Scam Shield (PDF)",
    link: `${VAULT_BASE}guides/ai-voice-scam-shield.pdf`,
    details: "Verify urgent money calls by calling back on the real saved number + asking your family safe-word.",
  },
  HACK: {
    keyword: "HACK",
    title: "Phone & SIM 3-Lock Security Shield (PDF)",
    link: `${VAULT_BASE}guides/phone-sim-shield-2026.pdf`,
    details: "Enable SIM Lock, Authenticator 2FA, and review linked devices weekly.",
  },
  ORACLE: {
    keyword: "ORACLE",
    title: "Oracle Always-Free Cloud VPS Setup Guide (PDF)",
    link: `${VAULT_BASE}guides/oracle-free-tier-2026.pdf`,
    details: "Arm Ampere A1 + AMD Micro VMs + 200 GB Block Storage FREE.",
  },
  YUVA: {
    keyword: "YUVA",
    title: "YUVA AI for ALL — Free Govt Certificate Guide (PDF)",
    link: `${VAULT_BASE}guides/yuva-ai-certificate.pdf`,
    details: "Official IndiaAI Mission self-paced course on FutureSkills Prime / iGOT — ₹0 official certificate.",
  },
  ANDROID: {
    keyword: "ANDROID",
    title: "Android Anti-Theft 3-Lock Protection Checklist (PDF)",
    link: `${VAULT_BASE}guides/android-theft-protection.pdf`,
    details: "Settings -> Google -> All services -> Theft protection -> ON (Theft Detection, Offline Lock, Remote Lock).",
  },
};

const IG_FOLLOW_PUBLIC_REPLIES = [
  (u, h) => `${u}Pehle @${h} ko Follow kar lo, phir apna DM/Message Requests check karo — is video ka exact link bhej diya hai! 📩🔥`,
  (u, h) => `${u}@${h} ko Follow karke inbox kholo — is video ki step-by-step PDF & link DM kar diya hai! 🚀`,
  (u, h) => `${u}Sent! Pehle @${h} ko Follow kar lena taaki DM mein direct guide turant unlock ho jaye ✅📩`,
  (u, h) => `${u}Inbox check karo! @${h} ko Follow karte hi is video ka poora blueprint mil jayega 🔥📩`,
];

const MEM_STORE = new Map();

export function normalizeVaultUrl(url) {
  if (!url) return "";
  let clean = String(url).trim().replace(/[.,;:!?)]+$/, "");
  clean = clean.replace(LEGACY_VAULT_RE, VAULT_BASE);
  if (clean.startsWith("https://nkur0016.github.io/vault/free-") && !clean.includes("/guides/")) {
    clean = clean.replace("https://nkur0016.github.io/vault/", `${VAULT_BASE}guides/`);
  }
  return clean;
}

async function stateGet(env, key) {
  if (env.STATE && typeof env.STATE.get === "function") {
    return env.STATE.get(key);
  }
  const item = MEM_STORE.get(key);
  if (!item) return null;
  if (Date.now() > item.exp) {
    MEM_STORE.delete(key);
    return null;
  }
  return item.val;
}

async function statePut(env, key, val, ttlSec = 86400 * 14) {
  const strVal = typeof val === "string" ? val : JSON.stringify(val);
  if (env.STATE && typeof env.STATE.put === "function") {
    const opts = ttlSec ? { expirationTtl: Math.max(60, ttlSec) } : undefined;
    return env.STATE.put(key, strVal, opts);
  }
  if (MEM_STORE.size > 3000) MEM_STORE.clear();
  MEM_STORE.set(key, { val: strVal, exp: Date.now() + (ttlSec || 86400) * 1000 });
}

async function verifyAdminKey(req, env) {
  const expected = (env.ADMIN_KEY || env.DASHBOARD_KEY || (await stateGet(env, "cfg:ADMIN_KEY")) || "").trim();
  if (!expected) return false;
  const url = new URL(req.url);
  const provided = (req.headers.get("X-Admin-Key") || url.searchParams.get("key") || "").trim();
  if (!provided || provided.length !== expected.length) return false;
  const enc = new TextEncoder();
  const [a, b] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(provided)),
    crypto.subtle.digest("SHA-256", enc.encode(expected)),
  ]);
  return crypto.subtle.timingSafeEqual(a, b);
}

function tokenizeTitle(str) {
  return String(str || "")
    .toLowerCase()
    .replace(/#shorts|#reels|[^\p{L}\p{N}\s]/gu, " ")
    .split(/\s+/)
    .filter((w) => w.length >= 3 && !["the", "and", "for", "with", "mein", "kaise", "karein", "karo", "free", "video"].includes(w));
}

export function titleSimilarity(a, b) {
  const ta = new Set(tokenizeTitle(a));
  const tb = new Set(tokenizeTitle(b));
  if (!ta.size || !tb.size) return 0;
  let inter = 0;
  for (const w of ta) if (tb.has(w)) inter++;
  return inter / Math.min(ta.size, tb.size);
}

async function loadCatalog(env) {
  const cached = await stateGet(env, "cache:vault_catalog_v4");
  if (cached) {
    try { return JSON.parse(cached); } catch {}
  }
  const url = env.CATALOG_URL || `${VAULT_BASE}guides/catalog.json`;
  try {
    const r = await fetch(url, { cf: { cacheTtl: 600 } });
    if (r.ok) {
      const data = await r.json();
      await statePut(env, "cache:vault_catalog_v4", JSON.stringify(data), 1800);
      return data;
    }
  } catch {}
  return { entries: [] };
}

/**
 * Strictly resolves the exact guide/details belonging to THIS specific video.
 * Never assigns an unrelated AI PDF to a non-matching documentary or gaming clip!
 */
export async function resolveVideoPack(env, { platform, videoId, title = "", description = "", explicitMap = null }) {
  // 1. Check exact videoId mapping in KV (`video_map:youtube:<id>` or `video_map:instagram:<id>`)
  if (videoId) {
    const mappedRaw = explicitMap?.[videoId] || (await stateGet(env, `video_map:${platform}:${videoId}`));
    if (mappedRaw) {
      try {
        const m = typeof mappedRaw === "string" ? JSON.parse(mappedRaw) : mappedRaw;
        if (m && (m.link || m.keyword)) {
          const kw = String(m.keyword || m.cta_keyword || "").toUpperCase();
          const bp = BUILTIN_PACKS[kw] || {};
          return {
            hasGuide: true,
            title: m.title || title || bp.title || "Video Step-by-Step Guide",
            keyword: kw || "GUIDE",
            link: normalizeVaultUrl(m.link || m.primary_url || bp.link || VAULT_BASE),
            details: m.details || bp.details || "",
          };
        }
      } catch {}
    }
  }

  const combined = `${title}\n${description}`.trim();

  // 2. Extract explicit `Comment "KEYWORD"` and explicit non-social URLs from THIS video's own text
  const kwMatch = combined.match(CAPTION_KW_RE);
  const explicitKw = kwMatch ? kwMatch[1].toUpperCase() : "";
  const rawUrls = (combined.match(URL_RE) || [])
    .map(normalizeVaultUrl)
    .filter((u) => u && !/instagram\.com\/|youtube\.com\/shorts|youtu\.be\//i.test(u));

  if (explicitKw && BUILTIN_PACKS[explicitKw]) {
    const bp = BUILTIN_PACKS[explicitKw];
    return {
      hasGuide: true,
      title: title || bp.title,
      keyword: explicitKw,
      link: rawUrls.find((u) => u.endsWith(".pdf")) || bp.link,
      details: bp.details,
    };
  }

  // 3. Check specific keyword cue in title/description for known tutorial packs
  const specificKeys = ["BUILD", "VOICE", "NOTES", "AGENT", "STUDENT", "GOOGLE", "DEEPFAKE", "ORACLE", "YUVA", "ANDROID", "SCAM", "SAFE", "HACK"];
  const foundSpecific = specificKeys.find((k) => {
    if (k === "BUILD" && !/\b(website|site|deploy|bolt|build)\b/i.test(combined)) return false;
    if (k === "VOICE" && !/\b(voice|elevenlabs|tts|audio)\b/i.test(combined)) return false;
    if (k === "NOTES" && !/\b(notebooklm|podcast|lecture|notes|mind-?map)\b/i.test(combined)) return false;
    if (k === "AGENT" && !/\b(n8n|agent|workflow|automati)\b/i.test(combined)) return false;
    if (k === "STUDENT" && !/\b(college|student|github\s+pack|perks)\b/i.test(combined)) return false;
    if (k === "GOOGLE" && !/\b(google\s+ai|ai\s+studio|gemini\s+cli)\b/i.test(combined)) return false;
    if (k === "DEEPFAKE" && !/\b(deepfake|arup|210\s*crore|fake\s+video\s+call)\b/i.test(combined)) return false;
    return new RegExp(`\\b${k}\\b`, "i").test(combined);
  });

  if (foundSpecific && BUILTIN_PACKS[foundSpecific]) {
    const bp = BUILTIN_PACKS[foundSpecific];
    return {
      hasGuide: true,
      title: title || bp.title,
      keyword: foundSpecific,
      link: rawUrls.find((u) => u.endsWith(".pdf")) || bp.link,
      details: bp.details,
    };
  }

  // 4. Match against synced Vault catalog by high title similarity (>= 0.6)
  if (title) {
    const catalog = await loadCatalog(env);
    let best = null;
    let bestScore = 0;
    for (const entry of catalog.entries || []) {
      const sc = titleSimilarity(title, entry.title || "");
      if (sc > bestScore) {
        bestScore = sc;
        best = entry;
      }
    }
    if (best && bestScore >= 0.6 && best.primary_url) {
      return {
        hasGuide: true,
        title: title || best.title,
        keyword: String(best.cta_keyword || explicitKw || "GUIDE").toUpperCase(),
        link: normalizeVaultUrl(best.primary_url),
        details: best.details || "",
      };
    }
  }

  // 5. If description itself contains a direct resource URL or explicit CTA keyword
  if (rawUrls.length > 0 || explicitKw) {
    return {
      hasGuide: true,
      title: title || "Video Resource Guide",
      keyword: explicitKw || "LINK",
      link: rawUrls[0] || VAULT_BASE,
      details: "",
    };
  }

  // No guide belongs to this video (e.g. pure entertainment/documentary/gaming clip)
  return {
    hasGuide: false,
    title: title || "",
    keyword: "",
    link: "",
    details: "",
  };
}

export function viewerWantsGuide(commentText, videoKeyword = "") {
  if (!commentText) return false;
  const clean = String(commentText).trim();
  if (videoKeyword && new RegExp(`(^|[^A-Za-z0-9])${videoKeyword}([^A-Za-z0-9]|$)`, "i").test(clean)) {
    return true;
  }
  return DETAIL_INTENT_RE.test(clean);
}

async function getCfg(env, name) {
  if (env[name]) return String(env[name]).trim();
  const v = await stateGet(env, `cfg:${name}`);
  return v ? String(v).trim() : "";
}

async function askGemini(env, systemPrompt, userPrompt, maxTokens = 110) {
  const apiKey = await getCfg(env, "GEMINI_API_KEY");
  if (!apiKey) return "";
  try {
    const r = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${apiKey}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: systemPrompt }] },
          contents: [{ role: "user", parts: [{ text: userPrompt }] }],
          generationConfig: { temperature: 0.55, maxOutputTokens: maxTokens },
        }),
      },
    );
    if (!r.ok) return "";
    const data = await r.json();
    return (data?.candidates?.[0]?.content?.parts?.[0]?.text || "").trim().replace(/^["']|["']$/g, "");
  } catch {
    return "";
  }
}

async function craftAccurateCommentReply(env, { commentText, videoTitle, videoDescription, pack, platform }) {
  if (!commentText || SPAM_RE.test(commentText)) return null;

  // If this video has a verified guide AND viewer asked for the keyword/link/details:
  if (pack.hasGuide && viewerWantsGuide(commentText, pack.keyword)) {
    if (platform === "youtube") {
      const shortSteps = pack.details ? ` (${pack.details.slice(0, 95).trim()})` : "";
      const msg = `Ye rahi is video ki exact detail${shortSteps} 👉 ${pack.link} 🔥 Subscribe zaroor kar lena!`;
      return msg.length <= 280 ? msg : `Ye rahi is video ki exact Free PDF Guide & steps 👉 ${pack.link} 🔥 Subscribe zaroor kar lena!`;
    }
    return null; // Instagram handles guide requests via Follow-First Public Reply + Private DM
  }

  // Otherwise, craft a natural reply strictly grounded on THIS video's own title/topic
  const sys = [
    "You reply as the creator to a viewer comment on YOUR specific YouTube/Instagram video.",
    "STRICT RULES:",
    "1. Reply in Roman Hinglish if the video/comment is Hindi/Hinglish, or clean English if English.",
    "2. Maximum 22 words, max 1 emoji. Sound warm, human, and specific to THIS video's exact topic.",
    "3. NEVER invent URLs, NEVER mention unrelated videos/guides, NEVER promise money.",
    "4. If the comment is spam, abusive, meaningless gibberish, or hateful, output ONLY: SKIP",
  ].join("\n");

  const ctaHint = pack.hasGuide && pack.keyword
    ? `\n(Optional: if helpful, mention they can comment "${pack.keyword}" for this video's free PDF guide.)`
    : "";

  const usr = `Video Title: ${videoTitle}\nVideo Summary: ${(videoDescription || "").slice(0, 300)}\nViewer Comment: ${commentText}${ctaHint}\nCreator Reply:`;
  const ai = await askGemini(env, sys, usr, 90);
  if (ai) {
    if (ai.toUpperCase().startsWith("SKIP")) return null;
    return ai.slice(0, 260);
  }

  // Safe topic-neutral fallback only for clear positive comments
  if (/\b(nice|great|awesome|mast|badiya|badhiya|super|thanks|shukriya|helpful|fire|op|love)\b|🔥|❤️|🙌|👏/i.test(commentText)) {
    if (pack.hasGuide && pack.keyword) {
      return `Bohat shukriya! 🙌 Is video ki free PDF guide chahiye toh "${pack.keyword}" comment kar do, aur Subscribe rakhna 🔥`;
    }
    return "Thanks for watching! 🙌 Subscribe karke rakhna, agla part aur bhi kamaal ka aa raha hai 🔥";
  }
  return null;
}

// ============================================================================
// INSTAGRAM GRAPH API: WEBHOOK (<1s) + 2-MIN CRON POLLING + FOLLOW-GATED DM
// ============================================================================
async function loadIgAccounts(env) {
  const accounts = [];
  const seen = new Set();
  if (env.IG_TOKEN && env.IG_USER_ID) {
    seen.add(String(env.IG_USER_ID));
    accounts.push({
      label: "primary_ig",
      user_id: String(env.IG_USER_ID),
      token: String(env.IG_TOKEN),
      handle: (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, ""),
    });
  }
  const regRaw = await stateGet(env, "ig_tokens_registry");
  if (regRaw) {
    try {
      const reg = JSON.parse(regRaw);
      for (const acc of Object.values(reg)) {
        if (acc?.user_id && acc?.token && !seen.has(String(acc.user_id))) {
          seen.add(String(acc.user_id));
          accounts.push({
            label: acc.label || "ig",
            user_id: String(acc.user_id),
            token: String(acc.token),
            handle: (acc.handle || env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, ""),
          });
        }
      }
    } catch {}
  }
  return accounts;
}

function igHost(token) {
  // Instagram Login tokens start with IG..., Facebook Page-linked Graph tokens start with EAA...
  return String(token || "").startsWith("IG") ? "https://graph.instagram.com" : "https://graph.facebook.com";
}

async function igGet(token, version, path, fieldsOrParams = "") {
  const host = igHost(token);
  const qs = typeof fieldsOrParams === "string"
    ? (fieldsOrParams ? `fields=${encodeURIComponent(fieldsOrParams)}` : "")
    : new URLSearchParams(fieldsOrParams).toString();
  const sep = qs ? "&" : "";
  const url = `${host}/${version || "v21.0"}/${path}?${qs}${sep}access_token=${encodeURIComponent(token)}`;
  const r = await fetch(url);
  if (!r.ok) return null;
  return r.json();
}

async function igPost(token, version, path, payload, asJson = false) {
  const host = igHost(token);
  const url = `${host}/${version || "v21.0"}/${path}?access_token=${encodeURIComponent(token)}`;
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": asJson ? "application/json" : "application/x-www-form-urlencoded" },
    body: asJson ? JSON.stringify(payload) : new URLSearchParams(payload),
  });
  const txt = await r.text();
  let parsed = null;
  try { parsed = JSON.parse(txt); } catch { parsed = { raw: txt }; }
  return { ok: r.ok, status: r.status, data: parsed };
}

function followGateTemplate(handle, title) {
  const profileUrl = `https://www.instagram.com/${handle}/`;
  return {
    attachment: {
      type: "template",
      payload: {
        template_type: "generic",
        elements: [{
          title: title ? `🎁 ${title.slice(0, 70)}` : "🎁 Aapka Video Guide Ready Hai!",
          subtitle: `Step 1: @${handle} ko FOLLOW karo · Step 2: Neeche button tap karo 👇`,
          buttons: [
            { type: "web_url", url: profileUrl, title: `Follow @${handle} ➕` },
            { type: "postback", title: "✅ Maine Follow Kar Liya", payload: "CHECK_FOLLOW" },
          ],
        }],
      },
    },
  };
}

function followGateTextPrompt(handle, title) {
  return (
    `👋 Ruko! Is video (${title || "Step-by-Step Guide"}) ka direct link unlock karne ke liye:\n\n` +
    `1️⃣ Pehle @${handle} profile khol kar FOLLOW button dabao (https://www.instagram.com/${handle}/)\n` +
    `2️⃣ Follow karke isi DM mein "DONE" likh kar bhejo — 1 second mein poora PDF & links khul jayenge! 🔓🔥`
  );
}

async function sendFollowGatedPrivateReply(acc, version, commentId, commenterId, pack, env) {
  const targetPath = igHost(acc.token).includes("facebook.com") ? `${acc.user_id}/messages` : "me/messages";
  // Save pack by both user_id (if present) and comment_id
  if (commenterId) {
    await statePut(env, `pack:${commenterId}`, pack, 86400 * 14);
  }
  await statePut(env, `pack_comment:${commentId}`, pack, 86400 * 14);

  // Try rich button template first; if Meta rejects templates on comment_id private_reply, immediately send clean text gate!
  const tplRes = await igPost(
    acc.token,
    version,
    targetPath,
    { recipient: { comment_id: commentId }, message: followGateTemplate(acc.handle, pack.title) },
    true,
  );
  if (tplRes.ok) return true;

  const txtRes = await igPost(
    acc.token,
    version,
    targetPath,
    { recipient: { comment_id: commentId }, message: { text: followGateTextPrompt(acc.handle, pack.title) } },
    true,
  );
  return txtRes.ok;
}

async function sendIgDm(acc, version, igsid, messageObj) {
  const targetPath = igHost(acc.token).includes("facebook.com") ? `${acc.user_id}/messages` : "me/messages";
  return igPost(acc.token, version, targetPath, { recipient: { id: igsid }, message: messageObj }, true);
}

async function processSingleIgComment({ acc, env, mediaId, mediaCaption = "", commentId, commentText, username = "", fromId = "" }) {
  if (!commentId || !commentText || SPAM_RE.test(commentText)) return { replied: false, dm: false };
  if (fromId && String(fromId) === String(acc.user_id)) return { replied: false, dm: false };
  if (username && username.toLowerCase() === acc.handle.toLowerCase()) return { replied: false, dm: false };
  if (await stateGet(env, `c:${commentId}`)) return { replied: false, dm: false };

  const version = env.GRAPH_VERSION || "v21.0";
  let caption = mediaCaption;
  if (!caption && mediaId) {
    const cachedCap = await stateGet(env, `ig_cap:${mediaId}`);
    if (cachedCap) {
      caption = cachedCap;
    } else {
      const m = await igGet(acc.token, version, `${mediaId}`, "id,caption");
      caption = m?.caption || "";
      if (caption) await statePut(env, `ig_cap:${mediaId}`, caption, 86400 * 7);
    }
  }

  const firstLine = (caption.split("\n")[0] || "").trim().slice(0, 110);
  const pack = await resolveVideoPack(env, {
    platform: "instagram",
    videoId: mediaId,
    title: firstLine,
    description: caption,
  });

  const wants = pack.hasGuide && viewerWantsGuide(commentText, pack.keyword);
  await statePut(env, `c:${commentId}`, "1", 86400 * 21);

  if (wants) {
    const dmOk = await sendFollowGatedPrivateReply(acc, version, commentId, fromId, pack, env);
    const tag = username ? `@${username} ` : "";
    const fn = IG_FOLLOW_PUBLIC_REPLIES[Math.floor(Math.random() * IG_FOLLOW_PUBLIC_REPLIES.length)];
    const pubText = dmOk
      ? fn(tag, acc.handle)
      : `${tag}Pehle @${acc.handle} ko Follow karo aur "${pack.keyword}" DM kar do — turant direct PDF link aa jayega! 📩🔥`;
    const pubRes = await igPost(acc.token, version, `${commentId}/replies`, { message: pubText }, false);
    return { replied: pubRes.ok, dm: dmOk };
  }

  // Genuine non-keyword comment: reply accurately in context of THIS Reel
  const natural = await craftAccurateCommentReply(env, {
    commentText,
    videoTitle: firstLine,
    videoDescription: caption,
    pack,
    platform: "instagram",
  });
  if (natural) {
    const tag = username ? `@${username} ` : "";
    const pubRes = await igPost(acc.token, version, `${commentId}/replies`, { message: `${tag}${natural}`.slice(0, 280) }, false);
    return { replied: pubRes.ok, dm: false };
  }
  return { replied: false, dm: false };
}

async function handleIgUnlockOrCheckFollow(acc, env, igsid) {
  const version = env.GRAPH_VERSION || "v21.0";
  const prof = await igGet(acc.token, version, `${igsid}`, "username,is_user_follow_business");
  let pack = {
    title: "Free AI & Creator Guide Vault",
    link: VAULT_BASE,
    details: "All verified free tools, prompts & step-by-step PDFs.",
  };
  const saved = await stateGet(env, `pack:${igsid}`);
  if (saved) {
    try { pack = { ...pack, ...(typeof saved === "string" ? JSON.parse(saved) : saved) }; } catch {}
  }

  const retryKey = `retry:${igsid}`;
  const alreadyRetried = await stateGet(env, retryKey);
  const isFollowing = prof?.is_user_follow_business === true || (prof?.is_user_follow_business === undefined && Boolean(alreadyRetried));

  if (isFollowing) {
    const detailBlock = pack.details ? `\n\n📌 Quick Steps:\n${pack.details}` : "";
    await sendIgDm(acc, version, igsid, {
      text: `Shukriya Follow karne ke liye ${prof?.username ? "@" + prof.username : ""}! 🙌\n\n🎁 ${pack.title}${detailBlock}\n\n🔗 Direct PDF / Official Link:\n${normalizeVaultUrl(pack.link)}\n\nKoi bhi sawaal ho toh isi DM mein pooch sakte ho — 24/7 active hai! 🚀`,
    });
    return true;
  }

  await statePut(env, retryKey, "1", 3600 * 6);
  const tpl = await sendIgDm(acc, version, igsid, followGateTemplate(acc.handle, "Abhi Follow nahi dikh raha 🙂"));
  if (!tpl.ok) {
    await sendIgDm(acc, version, igsid, {
      text: `Abhi aapka Follow nahi dikh raha 🙂\nPehle https://www.instagram.com/${acc.handle}/ khol kar Follow dabao, phir yahin "DONE" bhejo — turant link unlock ho jayega! 🔓`,
    });
  }
  return false;
}

async function handleIgDmMessage(acc, env, igsid, text) {
  const raw = String(text || "").trim();
  if (!raw || SPAM_RE.test(raw)) return;
  const up = raw.toUpperCase();
  const version = env.GRAPH_VERSION || "v21.0";

  // 1. Follow confirmation keywords
  if (/\b(DONE|FOLLOWED|KAR LIYA|KAR DIYA|HO GAYA|UNLOCK)\b/i.test(raw)) {
    await handleIgUnlockOrCheckFollow(acc, env, igsid);
    return;
  }

  // 2. Direct keyword request inside DM (e.g. BUILD, GOOGLE, STUDENT, VOICE, NOTES, AGENT)
  const hitKw = Object.keys(BUILTIN_PACKS).find((k) => new RegExp(`(^|[^A-Z0-9])${k}([^A-Z0-9]|$)`, "i").test(up));
  if (hitKw) {
    const pack = BUILTIN_PACKS[hitKw];
    await statePut(env, `pack:${igsid}`, pack, 86400 * 14);
    await handleIgUnlockOrCheckFollow(acc, env, igsid);
    return;
  }

  // 3. 24/7 Conversational AI DM Assistant ("DM mein bhi kuch run rakhna kabhi bhi jiski need pad sakti ho")
  const catalogSummary = Object.values(BUILTIN_PACKS)
    .map((p) => `- ${p.keyword}: ${p.title} (${p.link})`)
    .join("\n");
  const sys = [
    `You are the helpful 24/7 Instagram DM assistant for @${acc.handle} (AI tools, automation, student perks & creator workflows).`,
    "Reply warmly in Roman Hinglish (or English if the user wrote pure English) in 1 to 3 concise sentences.",
    `Available free PDF guides (only share the exact URL that matches what they need, or ${VAULT_BASE} for the full vault):`,
    catalogSummary,
    "Never invent fake URLs or promise money. For business/collab inquiries, ask them to share details right here.",
  ].join("\n");

  const aiReply = await askGemini(env, sys, `Follower DM: ${raw}`, 150);
  if (aiReply) {
    await sendIgDm(acc, version, igsid, { text: aiReply.slice(0, 900) });
  } else if (DETAIL_INTENT_RE.test(raw)) {
    await statePut(env, `pack:${igsid}`, { title: "All Free AI Guides Vault", link: VAULT_BASE, details: "" }, 86400 * 7);
    await handleIgUnlockOrCheckFollow(acc, env, igsid);
  }
}

async function runInstagramPollingSweep(env) {
  const accounts = await loadIgAccounts(env);
  const version = env.GRAPH_VERSION || "v21.0";
  let totalReplies = 0;
  let totalDms = 0;
  const errors = [];

  for (const acc of accounts) {
    try {
      const mediaResp = await igGet(acc.token, version, `${acc.user_id}/media`, {
        fields: "id,caption,timestamp",
        limit: "10",
      });
      for (const m of mediaResp?.data || []) {
        const mid = String(m.id);
        const caption = String(m.caption || "");
        if (caption) await statePut(env, `ig_cap:${mid}`, caption, 86400 * 7);

        const cResp = await igGet(acc.token, version, `${mid}/comments`, {
          fields: "id,text,username,from,replies{id,username}",
          limit: "25",
        });
        for (const c of cResp?.data || []) {
          if (totalReplies >= 15) break;
          const existingReplies = c?.replies?.data || [];
          if (existingReplies.some((r) => (r.username || "").toLowerCase() === acc.handle.toLowerCase())) {
            await statePut(env, `c:${c.id}`, "1", 86400 * 21);
            continue;
          }
          const res = await processSingleIgComment({
            acc,
            env,
            mediaId: mid,
            mediaCaption: caption,
            commentId: String(c.id),
            commentText: String(c.text || ""),
            username: String(c.username || c.from?.username || ""),
            fromId: String(c.from?.id || ""),
          });
          if (res.replied) totalReplies++;
          if (res.dm) totalDms++;
        }
      }
    } catch (e) {
      errors.push(`ig:${acc.label}:${String(e).slice(0, 120)}`);
    }
  }
  return { accounts: accounts.length, replies: totalReplies, dms: totalDms, errors };
}

// ============================================================================
// YOUTUBE DATA API v3: 2-MIN MULTI-CHANNEL AUTO-REPLY + STARTER COMMENTS
// ============================================================================
async function loadYtAccounts(env) {
  const out = [];
  const seenRefresh = new Set();
  const fallbackCid = await getCfg(env, "YOUTUBE_CLIENT_ID");
  const fallbackCsec = await getCfg(env, "YOUTUBE_CLIENT_SECRET");

  const addCandidate = (label, rawObj) => {
    if (!rawObj) return;
    const rt = String(rawObj.refresh_token || "").trim();
    const cid = String(rawObj.client_id || fallbackCid || "").trim();
    const csec = String(rawObj.client_secret || fallbackCsec || "").trim();
    if (!rt || !cid || !csec || seenRefresh.has(rt)) return;
    seenRefresh.add(rt);
    out.push({ label, refresh_token: rt, client_id: cid, client_secret: csec });
  };

  if (env.YT_PRIMARY_TOKEN_JSON) {
    try { addCandidate("in1", JSON.parse(env.YT_PRIMARY_TOKEN_JSON)); } catch {}
  }
  const regRaw = await stateGet(env, "yt_tokens_registry");
  if (regRaw) {
    try {
      const reg = JSON.parse(regRaw);
      for (const [slot, tokObj] of Object.entries(reg)) {
        addCandidate(slot, typeof tokObj === "string" ? JSON.parse(tokObj) : tokObj);
      }
    } catch {}
  }
  return out;
}

async function getYtAccessToken(env, ytAcc) {
  const cacheKey = `yt_access:${ytAcc.label}`;
  const cached = await stateGet(env, cacheKey);
  if (cached) return cached;

  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: ytAcc.client_id,
      client_secret: ytAcc.client_secret,
      refresh_token: ytAcc.refresh_token,
      grant_type: "refresh_token",
    }),
  });
  if (!r.ok) {
    throw new Error(`yt_oauth_${ytAcc.label}_${r.status}`);
  }
  const data = await r.json();
  const tok = data.access_token;
  await statePut(env, cacheKey, tok, Math.max(300, (data.expires_in || 3500) - 300));
  return tok;
}

async function ytApiGet(accessToken, endpoint, params) {
  const qs = new URLSearchParams(params).toString();
  const r = await fetch(`https://www.googleapis.com/youtube/v3/${endpoint}?${qs}`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  if (!r.ok) {
    throw new Error(`yt_get_${endpoint}_${r.status}`);
  }
  return r.json();
}

async function ytApiPost(accessToken, endpoint, params, bodyObj) {
  const qs = new URLSearchParams(params).toString();
  const r = await fetch(`https://www.googleapis.com/youtube/v3/${endpoint}?${qs}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(bodyObj),
  });
  const txt = await r.text();
  if (!r.ok) {
    throw new Error(`yt_post_${endpoint}_${r.status}:${txt.slice(0, 140)}`);
  }
  return JSON.parse(txt);
}

async function getYtVideoMeta(env, accessToken, videoId) {
  if (!videoId) return { title: "", description: "" };
  const ck = `yt_vid_meta:${videoId}`;
  const cached = await stateGet(env, ck);
  if (cached) {
    try { return JSON.parse(cached); } catch {}
  }
  const data = await ytApiGet(accessToken, "videos", { part: "snippet", id: videoId });
  const sn = data?.items?.[0]?.snippet || {};
  const meta = { title: String(sn.title || ""), description: String(sn.description || "") };
  if (meta.title) await statePut(env, ck, meta, 86400 * 7);
  return meta;
}

async function runYouTubeSweep(env) {
  const accounts = await loadYtAccounts(env);
  let totalReplies = 0;
  let starterPosted = 0;
  const errors = [];
  const handle = (env.IG_HANDLE || "neuralvortex_ai").replace(/^@/, "");

  // Check starter comments every ~10 mins (minute % 10 < 2) to keep daily quota tiny
  const nowMin = new Date().getUTCMinutes();
  const checkStarters = nowMin % 10 < 2;

  for (const acc of accounts) {
    try {
      const token = await getYtAccessToken(env, acc);
      let myCid = await stateGet(env, `yt_cid:${acc.label}`);
      let uploadsPl = await stateGet(env, `yt_upl:${acc.label}`);
      if (!myCid || !uploadsPl) {
        const chData = await ytApiGet(token, "channels", { part: "id,contentDetails", mine: "true" });
        const ch = chData?.items?.[0];
        if (!ch) continue;
        myCid = ch.id;
        uploadsPl = ch.contentDetails?.relatedPlaylists?.uploads || "";
        await statePut(env, `yt_cid:${acc.label}`, myCid, 86400 * 30);
        if (uploadsPl) await statePut(env, `yt_upl:${acc.label}`, uploadsPl, 86400 * 30);
      }

      // 1. Reply to new viewer comments across the entire channel (costs only 1 quota unit!)
      const threadsResp = await ytApiGet(token, "commentThreads", {
        part: "snippet,replies",
        allThreadsRelatedToChannelId: myCid,
        maxResults: "25",
        order: "time",
        textFormat: "plainText",
      });

      for (const it of threadsResp?.items || []) {
        if (totalReplies >= 15) break;
        const sn = it.snippet || {};
        const top = sn.topLevelComment;
        if (!top?.id) continue;
        const cid = String(top.id);
        const authorCid = top.snippet?.authorChannelId?.value || "";
        if (authorCid === myCid) continue;
        if ((sn.totalReplyCount || 0) > 0) continue;
        if (await stateGet(env, `yt_done:${cid}`)) continue;

        const ctext = String(top.snippet?.textDisplay || "").trim();
        const vid = String(sn.videoId || "");
        const vmeta = await getYtVideoMeta(env, token, vid);
        const pack = await resolveVideoPack(env, {
          platform: "youtube",
          videoId: vid,
          title: vmeta.title,
          description: vmeta.description,
        });

        const replyText = await craftAccurateCommentReply(env, {
          commentText: ctext,
          videoTitle: vmeta.title,
          videoDescription: vmeta.description,
          pack,
          platform: "youtube",
        });

        await statePut(env, `yt_done:${cid}`, "1", 86400 * 30);
        if (replyText) {
          await ytApiPost(
            token,
            "comments",
            { part: "snippet" },
            { snippet: { parentId: cid, textOriginal: replyText.slice(0, 280) } },
          );
          totalReplies++;
        }
      }

      // 2. Auto-post starter Follow/Subscribe + Keyword CTA comment on newly-public guide videos
      if (checkStarters && uploadsPl) {
        const plResp = await ytApiGet(token, "playlistItems", {
          part: "contentDetails",
          playlistId: uploadsPl,
          maxResults: "10",
        });
        const recentIds = (plResp?.items || []).map((x) => x.contentDetails?.videoId).filter(Boolean);
        const unchecked = [];
        for (const vid of recentIds) {
          if (!(await stateGet(env, `yt_starter:${vid}`))) unchecked.push(vid);
        }
        if (unchecked.length > 0) {
          const vResp = await ytApiGet(token, "videos", { part: "snippet,status", id: unchecked.join(",") });
          for (const v of vResp?.items || []) {
            if (v.status?.privacyStatus !== "public") continue;
            const vid = v.id;
            const title = v.snippet?.title || "";
            const desc = v.snippet?.description || "";
            const pack = await resolveVideoPack(env, {
              platform: "youtube",
              videoId: vid,
              title,
              description: desc,
            });
            // Only post starter guide comment on videos that genuinely have a guide/CTA keyword!
            if (!pack.hasGuide || !pack.keyword) {
              await statePut(env, `yt_starter:${vid}`, "no_guide", 86400 * 60);
              continue;
            }
            const existingTh = await ytApiGet(token, "commentThreads", {
              part: "snippet",
              videoId: vid,
              maxResults: "15",
              textFormat: "plainText",
            }).catch(() => ({ items: [] }));
            const alreadyOwn = (existingTh.items || []).some(
              (th) => th.snippet?.topLevelComment?.snippet?.authorChannelId?.value === myCid,
            );
            if (!alreadyOwn) {
              const starter =
                `🔥 Free Step-by-Step PDF Guide: ${pack.link}\n` +
                `💬 Pehle Channel ko Subscribe karo aur neeche "${pack.keyword}" comment karo (ya Instagram @${handle} par Follow karke "${pack.keyword}" DM karo) — poora blueprint turant mil jayega! 🚀`;
              await ytApiPost(
                token,
                "commentThreads",
                { part: "snippet" },
                { snippet: { videoId: vid, topLevelComment: { snippet: { textOriginal: starter } } } },
              );
              starterPosted++;
            }
            await statePut(env, `yt_starter:${vid}`, "1", 86400 * 60);
          }
        }
      }
    } catch (e) {
      errors.push(`yt:${acc.label}:${String(e).slice(0, 120)}`);
    }
  }

  return { channels: accounts.length, replies: totalReplies, starters: starterPosted, errors };
}

export async function runCloudSweep(env) {
  const [yt, ig] = await Promise.all([runYouTubeSweep(env), runInstagramPollingSweep(env)]);
  const summary = {
    ts: new Date().toISOString(),
    youtube: yt,
    instagram: ig,
  };
  await statePut(env, "stats:last_sweep", summary, 86400 * 30);
  return summary;
}

// ============================================================================
// HTTP & CRON ENTRYPOINTS
// ============================================================================
export default {
  async scheduled(_event, env, ctx) {
    ctx.waitUntil(runCloudSweep(env));
  },

  async fetch(req, env, ctx) {
    const url = new URL(req.url);

    // 1. Meta Webhook Verification Challenge (`GET /?hub.mode=subscribe...`)
    if (req.method === "GET" && url.searchParams.get("hub.mode") === "subscribe") {
      const verifyTok = await getCfg(env, "VERIFY_TOKEN");
      if (verifyTok && url.searchParams.get("hub.verify_token") === verifyTok) {
        return new Response(url.searchParams.get("hub.challenge"), { status: 200 });
      }
      return new Response("forbidden", { status: 403 });
    }

    // 2. Public Health & Live Diagnostic Endpoint (`GET /` or `GET /health`)
    if (req.method === "GET" && (url.pathname === "/" || url.pathname === "/health")) {
      const [ytAccs, igAccs, lastSweepRaw, gemKey] = await Promise.all([
        loadYtAccounts(env),
        loadIgAccounts(env),
        stateGet(env, "stats:last_sweep"),
        getCfg(env, "GEMINI_API_KEY"),
      ]);
      let lastSweep = null;
      try { lastSweep = lastSweepRaw ? JSON.parse(lastSweepRaw) : null; } catch {}
      return Response.json({
        ok: true,
        service: "Harmis 24/7 Cloud Auto-Comment + Follow-Gated Auto-DM v4.0",
        vault_url: VAULT_BASE,
        kv_bound: Boolean(env.STATE),
        gemini_configured: Boolean(gemKey),
        youtube_channels_active: ytAccs.map((a) => a.label),
        instagram_accounts_active: igAccs.map((a) => `${a.label}(@${a.handle})`),
        last_sweep: lastSweep,
      });
    }

    // 2b. One-Time Cryptographic Admin Key Bootstrap (`POST /api/bootstrap-key`)
    if (req.method === "POST" && url.pathname === "/api/bootstrap-key") {
      const existingKey = await stateGet(env, "cfg:ADMIN_KEY");
      const expectedNonce = await stateGet(env, "bootstrap:nonce");
      const body = await req.json().catch(() => ({}));
      if (existingKey || !expectedNonce || !body.nonce || body.nonce !== expectedNonce || !body.new_admin_key || String(body.new_admin_key).length < 24) {
        return Response.json({ ok: false, error: "bootstrap_closed" }, { status: 403 });
      }
      await statePut(env, "cfg:ADMIN_KEY", String(body.new_admin_key), 86400 * 365 * 5);
      if (env.STATE && typeof env.STATE.delete === "function") {
        await env.STATE.delete("bootstrap:nonce");
      }
      return Response.json({ ok: true });
    }

    // 3. Admin-Authenticated On-Demand Sweep (`POST /api/run-now`)
    if (req.method === "POST" && url.pathname === "/api/run-now") {
      if (!(await verifyAdminKey(req, env))) {
        return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
      }
      const res = await runCloudSweep(env);
      return Response.json({ ok: true, result: res });
    }

    // 4. Admin-Authenticated Token & Video-Map Sync (`POST /api/sync-tokens`)
    if (req.method === "POST" && url.pathname === "/api/sync-tokens") {
      if (!(await verifyAdminKey(req, env))) {
        return Response.json({ ok: false, error: "unauthorized" }, { status: 401 });
      }
      const body = await req.json();
      let ytSynced = 0;
      let igSynced = 0;
      let videosMapped = 0;

      if (body.config && typeof body.config === "object") {
        for (const [k, v] of Object.entries(body.config)) {
          if (v && ["GEMINI_API_KEY", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "VERIFY_TOKEN", "APP_SECRET"].includes(k)) {
            await statePut(env, `cfg:${k}`, String(v), 86400 * 365);
          }
        }
      }

      if (body.youtube_tokens && typeof body.youtube_tokens === "object") {
        const curRaw = await stateGet(env, "yt_tokens_registry");
        const cur = curRaw ? JSON.parse(curRaw) : {};
        for (const [slot, tok] of Object.entries(body.youtube_tokens)) {
          if (tok?.refresh_token) {
            cur[slot] = tok;
            ytSynced++;
          }
        }
        await statePut(env, "yt_tokens_registry", cur, 86400 * 365);
      }

      if (body.instagram_tokens && typeof body.instagram_tokens === "object") {
        const curRaw = await stateGet(env, "ig_tokens_registry");
        const cur = curRaw ? JSON.parse(curRaw) : {};
        for (const [slot, tok] of Object.entries(body.instagram_tokens)) {
          if (tok?.user_id && tok?.token) {
            cur[slot] = tok;
            igSynced++;
          }
        }
        await statePut(env, "ig_tokens_registry", cur, 86400 * 365);
      }

      if (Array.isArray(body.video_mappings)) {
        for (const m of body.video_mappings) {
          if (m?.platform && m?.video_id) {
            await statePut(env, `video_map:${m.platform}:${m.video_id}`, m, 86400 * 180);
            videosMapped++;
          }
        }
      }

      return Response.json({ ok: true, ytSynced, igSynced, videosMapped });
    }

    // 5. Meta Real-Time Webhook (`POST /` — <1s Instagram Comments & DMs)
    if (req.method === "POST") {
      const raw = await req.text();
      const appSec = await getCfg(env, "APP_SECRET");
      if (!(await validSignature(raw, req.headers.get("x-hub-signature-256"), appSec))) {
        return new Response("bad signature", { status: 401 });
      }
      const payload = JSON.parse(raw || "{}");
      ctx.waitUntil(handleMetaWebhook(payload, env).catch((e) => console.error("webhook_err", e)));
      return new Response("EVENT_RECEIVED", { status: 200 });
    }

    return new Response("ok", { status: 200 });
  },
};

async function handleMetaWebhook(body, env) {
  const accounts = await loadIgAccounts(env);
  if (!accounts.length) return;

  for (const entry of body.entry || []) {
    const myId = String(entry.id || "");
    const acc = accounts.find((a) => String(a.user_id) === myId) || accounts[0];

    for (const ch of entry.changes || []) {
      if (ch.field === "comments" || ch.field === "live_comments") {
        const v = ch.value || {};
        await processSingleIgComment({
          acc,
          env,
          mediaId: String(v.media?.id || ""),
          mediaCaption: "",
          commentId: String(v.id || ""),
          commentText: String(v.text || ""),
          username: String(v.from?.username || ""),
          fromId: String(v.from?.id || ""),
        });
      }
    }

    for (const m of entry.messaging || []) {
      const senderId = String(m.sender?.id || "");
      if (!senderId || senderId === myId || senderId === String(acc.user_id)) continue;
      if (m.postback?.payload === "CHECK_FOLLOW" || m.message?.quick_reply?.payload === "CHECK_FOLLOW") {
        await handleIgUnlockOrCheckFollow(acc, env, senderId);
      } else if (m.message?.text && !m.message.is_echo) {
        await handleIgDmMessage(acc, env, senderId, m.message.text);
      }
    }
  }
}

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
