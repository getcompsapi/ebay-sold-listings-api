// Mark dist/cjs as CommonJS so require("compsapi") loads it inside a "type": "module" package.
import { writeFileSync } from "node:fs";
writeFileSync(new URL("../dist/cjs/package.json", import.meta.url), JSON.stringify({ type: "commonjs" }) + "\n");
