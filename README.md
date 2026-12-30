# SLGS Music • GitHub Codespaces

Temporary Discord voice testing for server 802177353035808819 and application 1587751247124107316.

1. [Reset the previously shared bot token](https://discord.com/developers/applications/1587751247124107316/bot). Keep the new one private.
2. Extract the archive locally. Create a private GitHub repository and upload the extracted files together at the repository root. Commit changes.
3. Choose Code → Codespaces → Create codespace on main. Use the default Linux image with Python 3.11 or 3.12, npm and sudo.
4. Open Terminal → New Terminal and run the command below. Wait for installation and the hidden prompt. Paste the new bot token once and press Enter. No characters appear while pasting.

```bash
bash start.sh
```

For repeat use, optionally add DISCORD_TOKEN under GitHub account Settings → Codespaces → Secrets with access only to this repository before creating the codespace. Never commit a token. The launcher also accepts a hidden prompt without saving the token to disk.

Wait for “SLGS Music online”. Join a normal voice channel and select /play in a text channel. Enter an artist and title, one YouTube video URL or a public Spotify track URL. Spotify metadata is used to find a YouTube recording, which can differ. No playlists or live streams. Only use content you have permission to play.

Use /queue, /pause, /resume, /skip or /stop. People in the same voice channel share playback controls. The bot leaves after two minutes with an empty queue.

## Troubleshooting

- Run `bash start.sh --check` to install dependencies and run offline tests without logging in.
- Missing Access means check the server ID and bot membership. Grant View Channel, Send Messages, Connect and Speak in the channels used.
- If a source fails, try another available video. Some YouTube requests from cloud addresses may be blocked. Codespaces networking may also affect voice connectivity.
- Stop any other copy of the bot before testing. Ctrl+C ends the process. Stop the codespace separately at https://github.com/codespaces to stop compute usage. Delete unused codespaces to release storage. The bot disconnects when the codespace stops.
