// Словарный бот: раз в день одна тема и 10 терминов из зашифрованной базы.
// Секреты GitHub: SLOVAR_BOT_TOKEN, SLOVAR_KEY, чат: SLOVAR_CHAT_ID (или DAILY_CHAT_ID).
// DRY_RUN=1 только печатает сообщение.
const fs = require("fs"), path = require("path"), crypto = require("crypto");

const SITE = "https://kuskuznetsova-ux.github.io/building_codes/slovar.html";
const TERMS_PER_DAY = 10;

function load(key) {
  const raw = fs.readFileSync(path.join(__dirname, "data.enc"));
  const d = crypto.createDecipheriv("aes-256-gcm", Buffer.from(key.trim(), "hex"), raw.subarray(0, 12));
  d.setAuthTag(raw.subarray(12, 28));
  return JSON.parse(Buffer.concat([d.update(raw.subarray(28)), d.final()]).toString("utf8"));
}

const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const pick = (list, n) => list[n % list.length];

// Перемешивание, одинаковое при каждом запуске: слова не повторяются, пока не пройдут все.
function shuffled(list) {
  const h = s => crypto.createHash("sha1").update(s).digest("hex");
  return list.map(x => [h(x[0]), x]).sort((a, b) => (a[0] < b[0] ? -1 : 1)).map(p => p[1]);
}

function theme(db, day) {
  const turn = Math.floor(day / 3);
  if (day % 3 === 0) {
    const g = pick(db.grammar, turn);
    return `📘 <b>Грамматика: ${esc(g[0])}</b>\n${esc(g[1])}\n<code>${esc(g[2])}</code>\n\n` +
      g[3].slice(0, 3).map(e => `• ${esc(e[0])}: <i>${esc(e[1])}</i>\n  ${esc(e[2])}`).join("\n");
  }
  if (day % 3 === 1) {
    const s = pick(db.stages, turn);
    return `🏗 <b>Стадия ${esc(s[0])}: ${esc(s[1])}</b>\nРФ: ${esc(s[2])}\nUK: ${esc(s[3])}\n\n${esc(s[4])}`;
  }
  const d = pick(db.sheets, turn);
  return `📐 <b>Лист из документации: ${esc(d[0])}</b>\n${esc(d[1])}\n\n${esc(d[2])}`;
}

function message(db, day) {
  const terms = shuffled(db.terms);
  const words = [];
  for (let k = 0; k < TERMS_PER_DAY; k++) {
    const t = pick(terms, day * TERMS_PER_DAY + k);
    words.push(`${k + 1}. <b>${esc(t[0])}</b>: ${esc(t[1])}`);
  }
  return `${theme(db, day)}\n\n———\n🔤 <b>Термины дня</b>\n${words.join("\n")}\n\n<a href="${SITE}">Открыть словарь</a>`;
}

async function main() {
  const db = load(process.env.SLOVAR_KEY || "");
  const day = Math.floor(Date.now() / 86400000) + Number(process.env.DAY_SHIFT || 0);
  const text = message(db, day);
  if (process.env.DRY_RUN) return console.log(text);

  const token = process.env.SLOVAR_BOT_TOKEN, chat = process.env.SLOVAR_CHAT_ID;
  if (!token || !chat) throw new Error("Не заданы SLOVAR_BOT_TOKEN или чат.");
  const r = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ chat_id: chat, text, parse_mode: "HTML", disable_web_page_preview: true }),
  });
  const answer = await r.json();
  if (!answer.ok) throw new Error("Telegram: " + answer.description);
  console.log("Отправлено.");
}

// Текст ошибки без стека: журнал репозитория публичный.
main().catch(e => { console.error(e.message); process.exit(1); });
