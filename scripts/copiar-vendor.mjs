import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";

const projectRoot = resolve(import.meta.dirname, "..");

const assets = [
  ["node_modules/lucide/dist/umd/lucide.min.js", "static/vendor/lucide.min.js"],
  ["node_modules/chart.js/dist/chart.umd.min.js", "static/vendor/chart.umd.min.js"],
  [
    "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
    "static/fonts/inter-latin-wght-normal.woff2",
  ],
  ["node_modules/lucide/LICENSE", "static/vendor/LICENSE-lucide.txt"],
  ["node_modules/chart.js/LICENSE.md", "static/vendor/LICENSE-chartjs.md"],
  [
    "node_modules/@fontsource-variable/inter/LICENSE",
    "static/vendor/LICENSE-inter.txt",
  ],
];

for (const [source, destination] of assets) {
  const from = resolve(projectRoot, source);
  const to = resolve(projectRoot, destination);
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(from, to);
  console.log(`Copiado ${destination}`);
}
