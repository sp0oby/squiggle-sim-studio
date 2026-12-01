# Connect the Studio to YouTube (one time, about 10 minutes, free)

You already did most of this for Level 1 Human, so the quick way is to reuse that Google project.

## Quick way: reuse your Level 1 Human Google project
1. Copy `Level1Human\secrets\youtube_client_secret.json` into `WhatIfStudio\secrets\` (make the folder if needed).
2. Make the new channel on YouTube first (YouTube → your avatar → Settings → Add or manage your channels → Create a channel).
3. Start the Studio → click **youtube: connect** at the top. Sign in, and when Google asks which channel, pick the
   **new** channel. If it says "Google hasn't verified this app": **Advanced → Go to ... (unsafe)**. It's your own app.
   Allow **Manage your YouTube videos**.
- Both studios then share one Google project: one quota (about 6 uploads a day: plenty for 1 a day + 2 a week)
  and one audit (below), which covers both channels once it passes.
- If the project is still in **Testing** mode, sign-in expires every 7 days. Publishing the consent screen
  ("In production") avoids that.

## Fresh way: a new Google project
Follow `Level1Human\docs\YouTube-Connect.md` steps 1 to 4 with the name `What If Studio`, and save the key file
as `WhatIfStudio\secrets\youtube_client_secret.json`. Then step 3 above.

## Private until Google's audit passes
Google locks videos uploaded through the API by **unaudited** projects to **Private**. Until the audit passes,
Autopilot still uploads every day with the title, description and tags filled in. The dashboard shows
"Uploaded (private)": open it in YouTube Studio → **Visibility → Public**, then click **I made it public**.
- To lift it, fill in Google's free **YouTube API Services audit** form: https://support.google.com/youtube/contact/yt_api_form
  Describe it as: *"A personal desktop tool that uploads videos to my own channels (Level 1 Human and Squiggle Sim)
  Simulated). One user (me), about one upload a day, no other users' data."* Approval usually takes a few weeks.
- After it passes, Autopilot schedules each video to go public on its own.

## Safety
- Only you can switch Autopilot on (the dashboard switch). The agent team has no way to publish.
- Autopilot uploads only videos that passed the Critic's review AND the automated checks, scheduled a few hours
  ahead (Settings → "Go public after"). **Stop it** in the dashboard keeps it private.
- To disconnect at any time: https://myaccount.google.com/permissions → remove access, and delete `secrets/youtube_token.json`.
