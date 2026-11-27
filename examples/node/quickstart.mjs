// Sold listings and price stats for one search. npm install compsapi
import { CompsAPI } from "compsapi";

const q = process.argv.slice(2).join(" ") || "nintendo switch oled";
const client = new CompsAPI(); // COMPSAPI_API_KEY

const res = await client.sold({ q, days: 30, condition: "used", stats: true, size: 50 });
const s = res.stats;
console.log(`${q}: median $${s.median}, middle half $${s.p25} to $${s.p75}, ${s.used_for_stats} sales`);
for (const item of res.items.slice(0, 10)) {
  console.log(`  ${item.last_sold.slice(0, 10)}  $${item.price}  ${item.title.slice(0, 70)}`);
}
