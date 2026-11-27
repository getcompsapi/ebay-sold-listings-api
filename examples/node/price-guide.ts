// Median, range and count per search for a list of items. npm install compsapi
// Run: npx tsx price-guide.ts
import { CompsAPI, CompsAPIError, type SoldResponse } from "compsapi";

const client = new CompsAPI();
const searches = ["steam deck oled 512gb", "sony a7 iv body", "lego 10305 lion knights castle"];

interface Row { q: string; median?: number; p25?: number; p75?: number; n: number }

const rows: Row[] = [];
for (const q of searches) {
  try {
    const res: SoldResponse = await client.comps({ q, days: 90, exclude: ["junk", "ai_junk"] });
    const s = res.stats ?? {};
    rows.push({ q, median: s.median, p25: s.p25, p75: s.p75, n: s.used_for_stats ?? 0 });
  } catch (e) {
    if (e instanceof CompsAPIError) console.error(q, e.status, e.message);
    else throw e;
  }
}
console.table(rows);
