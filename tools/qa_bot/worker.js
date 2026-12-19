// Бот-отвечальщик «Строительные нормы»: вопрос в Telegram -> поиск по тексту портала -> ответ Claude со ссылками.
// Cloudflare Worker. Секреты (Settings → Variables): TELEGRAM_BOT_TOKEN, WEBHOOK_SECRET, ALLOWED_CHAT_IDS; ANTHROPIC_API_KEY — необязателен:
// без него бот присылает найденные фрагменты портала со ссылками, с ним — отвечает связным текстом.
const INDEX_URL = "https://kuskuznetsova-ux.github.io/building_codes/qa-index.json";
const MODEL = "claude-sonnet-5-5";
const TOP_K = 8;

const SYSTEM = `Ты помощник по порталу «Строительные нормы» (сравнение норм России, Сербии, ЕС, Англии, ОАЭ (Дубай), Грузии, Индии).
Отвечай ТОЛЬКО по пронумерованным фрагментам портала ниже. Ничего не добавляй из своих знаний и не домысливай цифры.
Правила:
- Отвечай на языке вопроса (по-русски или по-английски), кратко и по делу; если вопрос про сравнение стран — по странам.
- После каждого утверждения ставь номер фрагмента в квадратных скобках, например [2].
- Если в фрагментах ответа нет, нет данных по стране или там стоит ⏳ (не сверено) — прямо скажи: «в портале этого нет» (или «не сверено»), и не заполняй пробел догадками.
- Указывай пункты и документы (СП, DBC, UAE FLSC, Пост. № 41 и т. д.) так, как они названы во фрагментах.
- В конце ничего про источники не пиши: ссылки добавит система.`;

let cache = { at: 0, idx: null };

async function loadIndex() {
  if (cache.idx && Date.now() - cache.at < 600000) return cache.idx;
  const r = await fetch(INDEX_URL, { cf: { cacheTtl: 600 } });
  if (!r.ok) throw new Error("index " + r.status);
  const idx = await r.json();
  for (const c of idx) c.k = tokens(c.t + " " + c.x);
  const df = new Map();
  let total = 0;
  for (const c of idx) {
    total += c.k.length;
    for (const w of new Set(c.k)) df.set(w, (df.get(w) || 0) + 1);
  }
  cache = { at: Date.now(), idx: { chunks: idx, df, avg: total / idx.length } };
  return cache.idx;
}

export function tokens(s) {
  const out = [];
  for (const w of s.toLowerCase().replace(/ё/g, "е").match(/[a-zа-я0-9]+/g) || []) {
    if (/^\d+$/.test(w)) { out.push(w); continue; }
    if (w.length < 3) continue;
    out.push(w.slice(0, 5));
  }
  return out;
}

const SYN = [["дубае", "оаэ", "uae", "dubai"], ["дубай", "оаэ", "uae", "dubai"], ["эмират", "оаэ", "uae"], ["грузи", "ge", "georgia"],
  ["росси", "ru", "рф"], ["сербс", "serbia"], ["англи", "uk", "england"], ["инди", "india"]];

export function search(index, query, k = TOP_K) {
  let extra = "";
  const low = query.toLowerCase().replace(/ё/g, "е");
  for (const [stem, ...add] of SYN) if (low.includes(stem.slice(0, 5))) extra += " " + add.join(" ");
  const q = [...new Set(tokens(query + extra))];
  const N = index.chunks.length;
  const scored = [];
  for (const c of index.chunks) {
    const tf = new Map();
    for (const w of c.k) tf.set(w, (tf.get(w) || 0) + 1);
    let s = 0;
    for (const w of q) {
      const f = tf.get(w);
      if (!f) continue;
      const n = index.df.get(w) || 0;
      const idf = Math.log(1 + (N - n + 0.5) / (n + 0.5));
      s += idf * (f * 2.2) / (f + 1.2 * (0.25 + 0.75 * c.k.length / index.avg));
    }
    if (s > 0) scored.push([s, c]);
  }
  scored.sort((a, b) => b[0] - a[0]);
  return scored.slice(0, k).map(x => x[1]);
}

async function ask(env, question, hits) {
  const ctx = hits.map((c, i) => `[${i + 1}] ${c.t}\n${c.x}`).join("\n\n");
  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": env.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({
      model: MODEL, max_tokens: 1000, system: SYSTEM,
      messages: [{ role: "user", content: `Фрагменты портала:\n\n${ctx}\n\nВопрос: ${question}` }],
    }),
  });
  if (!r.ok) throw new Error("anthropic " + r.status + " " + (await r.text()).slice(0, 200));
  const j = await r.json();
  return j.content.map(b => b.text || "").join("").trim();
}

const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

export function render(answer, hits) {
  const cited = [...new Set([...answer.matchAll(/\[(\d+)\]/g)].map(m => +m[1]))].filter(n => n >= 1 && n <= hits.length);
  const src = (cited.length ? cited : [1, 2, 3].filter(n => n <= hits.length));
  const seen = new Set();
  const links = [];
  for (const n of src) {
    const h = hits[n - 1];
    if (seen.has(h.u)) continue;
    seen.add(h.u);
    links.push(`• <a href="${h.u}">${esc(h.t)}</a>`);
  }
  let text = esc(answer);
  if (links.length) text += "\n\n<b>Где в портале:</b>\n" + links.join("\n");
  text += "\n\n<i>Ответ собран по тексту портала; перед использованием сверяйте с первоисточником.</i>";
  return text.slice(0, 4000);
}

export function renderFragments(hits, n = 4) {
  const parts = hits.slice(0, n).map(h => {
    const body = h.x.length > 600 ? h.x.slice(0, 600).replace(/\s+\S*$/, "") + "…" : h.x;
    return `• <a href="${h.u}">${esc(h.t)}</a>\n${esc(body)}`;
  });
  const text = "<b>Нашёл в портале:</b>\n\n" + parts.join("\n\n") +
    "\n\n<i>Это фрагменты портала без пересказа; ⏳ означает «не сверено». Перед использованием сверяйте с первоисточником.</i>";
  return text.slice(0, 4000);
}

// Страны, которых нет в портале: бот честно говорит об этом и называет основной нормативный документ страны.
// Названия даны из общих знаний, в портале не проверялись — поэтому в ответе стоит оговорка.
const PORTAL = "Россия, Сербия, ЕС, Англия, ОАЭ (Дубай), Грузия, Индия";
const OTHER = [
  [["германи", "germany", "немецк"], "Германия", "Musterbauordnung (MBO) и строительные законы земель (Landesbauordnungen), нормы DIN"],
  [["сша", "usa", "америк", "united states"], "США", "International Building Code (IBC), пожарные — NFPA 101 и International Fire Code (IFC)"],
  [["турци", "turkey", "türkiye"], "Турция", "«Положение о защите зданий от пожара» (Binaların Yangından Korunması Hakkında Yönetmelik) и Turkish Building Earthquake Code"],
  [["франци", "france"], "Франция", "Code de la construction et de l'habitation (CCH)"],
  [["канад", "canada"], "Канада", "National Building Code of Canada (NBC) и National Fire Code"],
  [["австрали", "australia"], "Австралия", "National Construction Code (NCC)"],
  [["китай", "china"], "Китай", "серия национальных стандартов GB, в том числе GB 50016 (пожарная безопасность зданий)"],
  [["казахстан", "kazakh"], "Казахстан", "строительные нормы СН РК и своды правил СП РК"],
  [["беларус", "belarus", "белорус"], "Беларусь", "технические нормативные правовые акты: СН и ТКП"],
  [["польш", "poland"], "Польша", "Rozporządzenie Ministra Infrastruktury w sprawie warunków technicznych, jakim powinny odpowiadać budynki i ich usytowanie"],
  [["итали", "italy"], "Италия", "NTC 2018 (Norme tecniche per le costruzioni) и противопожарный кодекс (Codice di prevenzione incendi, DM 3.08.2015)"],
];
const PORTAL_STEMS = ["росси", "рф", "russia", "сербс", "serbia", "евросоюз", "европ", "англи", "uk", "england", "оаэ", "эмират", "дубай", "дубае", "uae", "dubai", "грузи", "georgia", "инди", "india"];
const hasStem = (low, stem) => new RegExp("(^|[^a-zа-яё0-9])" + stem.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + (stem.length <= 4 ? "($|[^a-zа-яё0-9])" : "")).test(low);

export function unknownCountry(query) {
  const low = query.toLowerCase();
  if (PORTAL_STEMS.some(st => hasStem(low, st))) return null;
  const hit = OTHER.find(([stems]) => stems.some(st => hasStem(low, st)));
  if (!hit) return null;
  return `В портале нет данных по стране «${hit[1]}». Сейчас в портале: ${PORTAL}.\n\n` +
    `Основной документ, с которого обычно начинают: ${hit[2]}.\n` +
    `<i>Это подсказка из общих знаний, в портале она не проверялась: сверьте название и актуальную редакцию по официальному источнику.</i>`;
}

async function tg(env, method, body) {
  return fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/${method}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
  });
}

async function handle(env, msg) {
  const chat = msg.chat.id;
  const text = (msg.text || "").trim();
  if (!text) return;
  if (text === "/start" || text === "/help") {
    await tg(env, "sendMessage", { chat_id: chat, text: "Задайте вопрос по нормам — отвечу по тексту портала со ссылками на страницы и вкладки стран.\nНапример: «сколько выходов нужно с этажа парковки в Дубае?» или «how wide must a stair be in Georgia?»" });
    return;
  }
  await tg(env, "sendChatAction", { chat_id: chat, action: "typing" });
  try {
    const unk = unknownCountry(text);
    if (unk) {
      await tg(env, "sendMessage", { chat_id: chat, text: unk, parse_mode: "HTML", disable_web_page_preview: true });
      return;
    }
    const index = await loadIndex();
    const hits = search(index, text);
    if (!hits.length) {
      await tg(env, "sendMessage", { chat_id: chat, text: "В портале по этому вопросу ничего не нашлось. Попробуйте переформулировать." });
      return;
    }
    const out = env.ANTHROPIC_API_KEY ? render(await ask(env, text, hits), hits) : renderFragments(hits);
    await tg(env, "sendMessage", { chat_id: chat, text: out, parse_mode: "HTML", disable_web_page_preview: true });
  } catch (e) {
    console.log("error", String(e));
    await tg(env, "sendMessage", { chat_id: chat, text: "Не получилось ответить (временная ошибка). Попробуйте ещё раз через минуту." });
  }
}

export default {
  async fetch(request, env, ctx) {
    if (request.method !== "POST") return new Response("ok");
    if (request.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) return new Response("forbidden", { status: 403 });
    const upd = await request.json();
    const msg = upd.message;
    const allowed = (env.ALLOWED_CHAT_IDS || "").split(",").map(s => s.trim()).filter(Boolean);
    if (msg && allowed.includes(String(msg.chat.id))) ctx.waitUntil(handle(env, msg));
    return new Response("ok");
  },
};
