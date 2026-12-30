import asyncio,bot
from unittest.mock import Mock,AsyncMock,patch
assert bot.parse("https://youtu.be/abcdefghijk?t=2")==("video","abcdefghijk")
assert bot.parse("https://open.spotify.com/track/"+"x"*22+"?si=123")==("spotify","x"*22)
assert bot.parse("artist song")==("search","artist song")
for url in ["http://localhost","https://open.spotify.com/playlist/abc","https://youtube.com.fake/watch?v=abcdefghijk"]:
    try: bot.parse(url)
    except ValueError: continue
    raise AssertionError(url)
async def test():
    vc=Mock()
    vc.play.side_effect=lambda source,after:after(None)
    ch=AsyncMock()
    with patch.object(bot,'resolve',side_effect=lambda k,q:(q,'url')),patch.object(bot.discord,'FFmpegOpusAudio'):
        for q in ['first','second']: bot.pending.put_nowait(('search',q,ch))
        w=asyncio.create_task(bot.run(vc))
        await asyncio.wait_for(bot.pending.join(),3)
        w.cancel()
        await asyncio.gather(w,return_exceptions=True)
        assert [c.args[0] for c in ch.send.await_args_list]==['🎧 Playing • first','🎧 Playing • second']
asyncio.run(test())
print('Passed')
