# Channel 5 Setup Pack — Hidden Empires

## 1. Create Brand Channel (15 Seconds — Official YouTube Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) while signed into the Google account you want for this channel.
2. Click **Create a new channel** (or **Add or manage your channel(s)** -> **+ Create a channel**).
3. Enter Channel Name: **`Hidden Empires`**
4. Suggested Handles: `@HiddenEmpiresHistory, @LostCivilizationsLab, @EmpireChroniclesHQ`
5. Open **YouTube Studio -> Customization -> Branding**:
   - Upload Profile Picture: `avatar_800x800.png`
   - Upload Banner Image: `banner_2560x1440.png`
6. Open **YouTube Studio -> Settings -> Channel -> Feature eligibility**:
   - Verify phone number (unlocks **videos longer than 15 minutes** and **custom thumbnails** — required for 24-minute episodes!).

## 2. Copy-Paste Channel About Bio
```text
Forget memorizing royal birthdates — what did it ACTUALLY feel like to walk through an ancient metropolis, trade across 6,000 kilometers of desert without banks, or watch a million-person jungle city disappear in a single century?

Hidden Empires reconstructs forgotten civilizations through ledgers, trade maps, archaeological clues, and interactive historical decisions.

New empire documentary every day.
```

## 3. Channel Keywords (Studio -> Settings -> Channel -> Basic info)
```text
ancient civilizations documentary, lost cities history, daily life in history, silk road history, forgotten empires, world history explainer, archaeology mysteries, ancient economy explained
```

## 4. Connect to Automation (Official Google OAuth — Zero Passwords Shared)
Run this single command in `C:\GAMES\project harmis`:
```powershell
python -m harmis.network auth ch5_hidden_empires
```
Select **`Hidden Empires`** in Google's official browser popup and click **Allow**.
Token is saved isolated to: `secrets/yt_ch5_hidden_empires.json`

## 5. Run a Daily Episode
```powershell
# Fast 60-second visual test (no upload):
python -m harmis.network run ch5_hidden_empires --preview --no-upload

# Full 24-minute documentary + upload:
python -m harmis.network run ch5_hidden_empires --minutes 24 --privacy public
```
