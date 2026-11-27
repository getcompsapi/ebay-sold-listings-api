// Poll eBay live listings and print only the ones not seen before. npm install compsapi
// Every poll is one request; every 30 to 60 seconds per search is plenty.
import { CompsAPI } from "compsapi";

const client = new CompsAPI();
const q = process.argv.slice(2).join(" ") || "leica m6";
const seen = new Set();
let first = true;

async function poll() {
  const res = await client.active({ q, sort: "newly_listed", per_page: 50 });
  for (const l of res.items) {
    if (seen.has(l.item_id)) continue;
    seen.add(l.item_id);
    if (!first) console.log(`NEW  $${l.price}  ${l.title}  ${l.url}`);
  }
  if (first) console.log(`watching "${q}" (${seen.size} listings already up)`);
  first = false;
}

await poll();
setInterval(() => poll().catch((e) => console.error(e.message)), 60_000);
