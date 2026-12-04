// Проверка поиска и оформления ответа без сети: node tools/qa_bot/test_qa.mjs путь/к/qa-index.json
import fs from "node:fs";
import assert from "node:assert";
import { tokens, search, render } from "./worker.js";

const chunks = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const df = new Map(); let total = 0;
for (const c of chunks) { c.k = tokens(c.t + " " + c.x); total += c.k.length; for (const w of new Set(c.k)) df.set(w, (df.get(w) || 0) + 1); }
const index = { chunks, df, avg: total / chunks.length };

const cases = [
  ["сколько выходов с этажа автостоянки в Дубае", "avtostoyanki"],
  ["number of means of egress parking occupant load 500 1000 UAE", "avtostoyanki"],
  ["ширина лестницы в Грузии", "shirina"],
];
for (const [q, want] of cases) {
  const hits = search(index, q);
  console.log(q, "->", hits.slice(0, 3).map(h => h.u).join(" | "));
  assert(hits.some(h => h.u.includes(want)), `нет ${want} для «${q}»`);
}
const hits = search(index, "выходы стоянка");
const out = render("Ответ [1] и [2] и [99]", hits);
assert(out.includes("Где в портале") && out.includes("<a href=") && !out.includes("<script"));
assert(out.length <= 4000);
console.log("OK");
