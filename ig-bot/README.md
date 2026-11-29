# Instagram auto-reply + follow-gated auto-DM (24/7, free, laptop OFF)

**Runs on:** Cloudflare Workers, free plan (100,000 requests/day).
**Uses:** the official Instagram API with Instagram Login, so there's no ban risk.

## What it does
1. A viewer comments **ANYTHING** on any reel.
2. It replies publicly: "@user DM check karo 📩🔥". The reply text rotates.
3. It sends one private DM: "🎁 Guide ready hai. Pehle FOLLOW karo, phir button dabao 👇", with two buttons: [Follow karo ➕] [Follow kar liya ✅].
4. The viewer taps the button. The bot then checks the `is_user_follow_business` API field.
   - **Following** → it sends the guide link.
   - **Not following** → it asks again, politely.

## One-time setup (15 min)

### A. Meta app (you sign in)
1. Go to https://developers.facebook.com → **My Apps → Create App** → choose type **Business**.
2. Add the product **Instagram** → **API setup with Instagram login**.
3. Click **Add account** and log in with @neuralvortex_ai, which is already a Creator account. Then **Generate token**. This becomes `IG_TOKEN`.
4. Copy the **Instagram App Secret**. This becomes `APP_SECRET`.
5. Permissions: `instagram_business_basic`, `instagram_business_manage_comments`, `instagram_business_manage_messages`.
   - While the app is in development mode you can use them on your own account, as long as you are the app admin.
6. Turn on Instagram app → Settings → Privacy → Messages → **Connected tools: Allow access to messages**.

### B. Cloudflare (free)
```powershell
cd "C:\GAMES\project harmis\ig-bot"
npx wrangler login
npx wrangler kv namespace create STATE        # paste id into wrangler.toml
npx wrangler secret put IG_TOKEN
npx wrangler secret put APP_SECRET
npx wrangler secret put VERIFY_TOKEN          # any random word, e.g. nv-verify-2026
npx wrangler deploy                           # gives https://neuralvortex-ig-bot.<you>.workers.dev
```

### C. Webhook
In the Meta app, open Instagram → **Webhooks**:
- Callback URL: your workers.dev URL.
- Verify token: the same value you set as `VERIFY_TOKEN`.
- Subscribe to: **comments**, **messages**, **messaging_postbacks**.

Done. From now on it runs even when the laptop is off.

## Per-reel guide links
Set `REELS_JSON` in `wrangler.toml` like this: `{"<media_id>":{"link":"https://.../guide.pdf","title":"Digital Arrest Safety Kit"}}`.
`harmis` writes this automatically after each upload once the IG token exists.
