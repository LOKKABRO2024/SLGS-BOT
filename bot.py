import asyncio, re, logging, os
from urllib.parse import urlsplit, parse_qs
import discord, aiohttp, yt_dlp
from bs4 import BeautifulSoup

guild = discord.Object(id=802177353035808819)
class Music(discord.Client):
    async def setup_hook(self):
        if self.user.id != 1587751247124107316:
            raise RuntimeError("Wrong bot. Use the token for SLGS Music.")
        tree.copy_global_to(guild=guild)
        await tree.sync(guild=guild)
    async def on_ready(self):
        print("SLGS Music online as",self.user)

bot = Music(intents=discord.Intents.default(), allowed_mentions=discord.AllowedMentions.none())
tree = discord.app_commands.CommandTree(bot)
pending = asyncio.Queue(50)
lock = asyncio.Lock()
worker = current = None

def parse(q):
    q=q.strip().strip("<>")
    if not 1 <= len(q) <= 2000:
        raise ValueError
    if re.match(r'^(?:www\.|music\.|open\.)?(?:spotify\.com|youtube\.com|youtu\.be)/',q):
        q="https://"+q
    if "://" not in q:
        return "search",q
    u=urlsplit(q)
    if u.scheme not in ("http","https"):
        raise ValueError
    if u.hostname=="open.spotify.com":
        m=re.fullmatch(r"/(?:intl-[\w-]+/)?track/([A-Za-z0-9]{22})/?",u.path)
        if m:
            return "spotify",m[1]
    vid=""
    if u.hostname=="youtu.be":
        vid=u.path[1:]
    elif u.hostname in ("www.youtube.com","youtube.com","music.youtube.com","m.youtube.com"):
        vid=parse_qs(u.query).get("v",[""])[0] if u.path=="/watch" else re.sub("^/(shorts|live|embed)/","",u.path)
    if re.fullmatch("[A-Za-z0-9_-]{11}",vid):
        return "video",vid
    raise ValueError

async def spotify(key):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12)) as s:
        async with s.get("https://open.spotify.com/track/"+key,headers={"Accept-Language":"en-US"}) as r:
            r.raise_for_status()
            page=BeautifulSoup(await r.text(),"html.parser")
            title=page.select_one('meta[property="og:title"]')["content"]
            desc=page.select_one('meta[property="og:description"]')
            artist=desc["content"].split("·")[0].strip() if desc and "·" in desc["content"] else ""
            if not title or title=="Spotify":
                raise ValueError
            return f"{artist} {title} official audio".strip()

def resolve(kind,key):
    query="https://www.youtube.com/watch?v="+key if kind=="video" else "ytsearch1:"+key
    with yt_dlp.YoutubeDL(dict(quiet=True,noplaylist=True,format="bestaudio/best",
                              socket_timeout=12,retries=1,extractor_retries=1)) as y:
        data=y.extract_info(query,download=False)
        if "entries" in data:
            data=next(iter(data["entries"]))
        if data.get("is_live") or urlsplit(data["url"]).scheme!="https":
            raise ValueError
        return data["title"][:150],data["url"]

async def say(channel,msg):
    try:
        await channel.send(msg)
    except discord.HTTPException:
        pass

async def run(vc):
    global current
    while True:
        try:
            item=await asyncio.wait_for(pending.get(),120)
        except asyncio.TimeoutError:
            async with lock:
                if pending.empty():
                    await vc.disconnect(force=True)
                    return
            continue
        kind,key,channel=item
        current="Loading…"
        try:
            if kind=="spotify":
                key=await spotify(key)
            title,url=await asyncio.wait_for(asyncio.to_thread(resolve,kind,key),75)
            loop=asyncio.get_running_loop()
            done=loop.create_future()
            def finish(error,f=done):
                loop.call_soon_threadsafe(lambda: None if f.done() else f.set_result(error))
            source=discord.FFmpegOpusAudio(url,before_options="-nostdin -rw_timeout 15000000 -reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",options="-vn")
            try:
                vc.play(source,after=finish)
            except Exception:
                source.cleanup()
                raise
            current=discord.utils.escape_markdown(title)
            await say(channel,"🎧 Playing • "+current)
            error=await done
            if error:
                raise error
        except Exception:
            logging.exception("Playback failed")
            await say(channel,"Couldn't play that track. Try a different YouTube link or search by artist and title.")
        finally:
            current=None
            pending.task_done()

def room(i):
    state=i.user.voice
    return state.channel if state and isinstance(state.channel,discord.VoiceChannel) else None

@tree.command(description="Queue a song name, YouTube video or public Spotify track")
async def play(interaction:discord.Interaction,query:str):
    global worker
    i=interaction
    try:
        kind,key=parse(query)
    except ValueError:
        return await i.response.send_message("Enter a song name or a single YouTube video or Spotify track link.",ephemeral=True)
    await i.response.defer()
    async with lock:
        channel=room(i)
        vc=i.guild.voice_client
        if not channel or (vc and vc.channel!=channel):
            return await i.followup.send("Join my voice channel or an available voice channel if I'm idle.")
        if pending.full():
            return await i.followup.send("Queue full (50 waiting).")
        if not vc:
            try:
                vc=await channel.connect(self_deaf=True,timeout=20)
            except Exception:
                logging.exception("Voice connection")
                return await i.followup.send("Voice connection failed. Check Connect and Speak permissions and the console.")
        pending.put_nowait((kind,key,i.channel))
        if not worker or worker.done():
            worker=asyncio.create_task(run(vc))
        await i.followup.send("Added • "+discord.utils.escape_markdown(query[:150]))

@tree.command(description="Show current song and next ten requests")
async def queue(interaction:discord.Interaction):
    lines=[f"Now • {current or 'Idle'}",f"Waiting • {pending.qsize()}"]
    for n,(kind,key,_) in enumerate(list(pending._queue)[:10],1):
        label={"video":"youtu.be/","spotify":"open.spotify.com/track/","search":""}[kind]
        lines.append(f"{n}. "+label+discord.utils.escape_markdown(key[:60]))
    await interaction.response.send_message("\n".join(lines))

async def control(i,action):
    global worker
    async with lock:
        vc=i.guild.voice_client
        if not vc or room(i)!=vc.channel:
            return await i.response.send_message("Join my voice channel first.",ephemeral=True)
        if action=="stop":
            await i.response.defer()
            if worker:
                worker.cancel()
                await asyncio.gather(worker,return_exceptions=True)
                worker=None
            while not pending.empty():
                pending.get_nowait()
                pending.task_done()
            vc.stop()
            await vc.disconnect(force=True)
            return await i.followup.send("Queue cleared. Disconnected.")
        if action=="resume" and vc.is_paused():
            vc.resume()
            msg="Resumed."
        elif action=="pause" and vc.is_playing():
            vc.pause()
            msg="Paused."
        elif action=="skip" and (vc.is_playing() or vc.is_paused()):
            vc.stop()
            msg="Skipped."
        else:
            msg="That control isn't available right now."
        await i.response.send_message(msg)

def register(action,description):
    @tree.command(name=action,description=description)
    async def command(interaction:discord.Interaction):
        await control(interaction,action)
for action,desc in dict(skip="Skip current track",pause="Pause playback",resume="Continue playback",stop="Clear queue and leave voice").items():
    register(action,desc)

if __name__ == "__main__":
    import getpass, sys
    token = os.environ.pop("DISCORD_TOKEN", "").strip()
    if not token and sys.stdin.isatty():
        token = getpass.getpass("Paste your NEW Discord bot token (hidden), then Enter: ").strip()
    if not token:
        raise SystemExit("Set DISCORD_TOKEN in Codespaces secrets or start in an interactive terminal.")
    try:
        bot.run(token)
    except discord.LoginFailure:
        raise SystemExit("Discord rejected the token. Replace it and restart.")
