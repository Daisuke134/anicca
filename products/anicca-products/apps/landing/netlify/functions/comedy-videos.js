// comedy-videos.js: latest uploads of the 記者 (Kisha) YouTube channel, read from the public channel RSS feed.
// GET only. No secrets. Cached for 5 minutes at the edge so the comedy page stays current without a deploy.
const CHANNEL_ID = 'UCFGkrtiSTni-AZ9DUY6Q5EA';

export const handler = async (event) => {
  if (event.httpMethod && event.httpMethod !== 'GET') return { statusCode: 405, body: 'method not allowed' };
  try {
    const r = await fetch(`https://www.youtube.com/feeds/videos.xml?channel_id=${CHANNEL_ID}`);
    if (!r.ok) throw new Error(`feed ${r.status}`);
    const xml = await r.text();
    const videos = [...xml.matchAll(/<entry>[\s\S]*?<yt:videoId>(.*?)<\/yt:videoId>[\s\S]*?<title>(.*?)<\/title>[\s\S]*?<published>(.*?)<\/published>/g)]
      .slice(0, 12)
      .map((m) => ({
        id: m[1],
        title: m[2].replace(/&amp;/g, '&').replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>'),
        published: m[3].slice(0, 10),
      }));
    let flagship_views = null;
    try {
      const w = await fetch('https://www.youtube.com/watch?v=DUs8cyg9I7k', { headers: { 'user-agent': 'Mozilla/5.0', 'accept-language': 'en' } });
      const m = (await w.text()).match(/"viewCount":"(\d+)"/);
      if (m) flagship_views = Number(m[1]);
    } catch (e) { flagship_views = null; }
    return {
      statusCode: 200,
      headers: { 'content-type': 'application/json', 'cache-control': 'public, max-age=300' },
      body: JSON.stringify({ channel: 'https://www.youtube.com/@Impermanence-x4u', videos, flagship_views }),
    };
  } catch (e) {
    return { statusCode: 502, headers: { 'content-type': 'application/json' }, body: JSON.stringify({ error: String(e.message || e), videos: [] }) };
  }
};
