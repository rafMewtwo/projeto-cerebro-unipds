// Scraper generico de legendas (.vtt) — EXEMPLO.
//
// Este arquivo e um esqueleto que mostra a ideia geral:
//   1. Abre uma pagina (ou um embed) que contem um <video>
//   2. Espera o <track> da legenda aparecer
//   3. Baixa o .vtt
//   4. Salva em content/disciplinas/<disciplina>/aulas/
//
// Voce precisa ADAPTAR pra estrutura do seu proprio player/plataforma e
// usar apenas em conteudo que voce tem direito de acessar.
//
// Uso:
//   1. npm install
//   2. npx playwright install chromium
//   3. Edite aulas.js com os dados que voce tem permissao de capturar
//   4. node scrape.js

import { chromium } from "playwright";
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { AULAS, DISCIPLINA } from "./aulas.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, "..");
const OUT_DIR = join(ROOT, "content", "disciplinas", DISCIPLINA, "aulas");

function pad2(n) {
  return String(n).padStart(2, "0");
}

// Adapte este seletor pro player que voce usa.
async function captureFromPage(page, url) {
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 30000 });

  // Espera o <track> aparecer no <video> da pagina.
  const trackUrl = await page.waitForFunction(
    () => {
      const v = document.querySelector("video");
      if (!v) return null;
      const t = v.querySelector("track");
      return t && t.src ? t.src : null;
    },
    null,
    { timeout: 20000 }
  ).then((handle) => handle.jsonValue());

  const playerTitle = await page.title();
  return { trackUrl, playerTitle };
}

async function downloadVtt(context, url) {
  const res = await context.request.get(url, { timeout: 30000 });
  if (!res.ok()) throw new Error(`vtt download falhou: ${res.status()}`);
  return await res.text();
}

async function main() {
  await mkdir(OUT_DIR, { recursive: true });

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();

  let ok = 0;
  let fail = 0;
  for (const aula of AULAS) {
    const slug = `modulo${pad2(aula.modulo)}-aula${pad2(aula.aula)}`;
    try {
      if (!aula.source) throw new Error("source vazio");

      const { trackUrl, playerTitle } = await captureFromPage(page, aula.source);
      const vttText = await downloadVtt(context, trackUrl);

      const vttPath = join(OUT_DIR, `${slug}.vtt`);
      const metaPath = join(OUT_DIR, `${slug}.meta.json`);
      await writeFile(vttPath, vttText, "utf-8");

      const meta = {
        disciplina: DISCIPLINA,
        modulo: aula.modulo,
        aula: aula.aula,
        titulo: aula.titulo,
        professor: aula.professor || null,
        sourceUrl: aula.source,
        vttUrl: trackUrl,
        playerTitle,
        capturedAt: new Date().toISOString(),
      };
      await writeFile(metaPath, JSON.stringify(meta, null, 2), "utf-8");

      console.log(`[ok]   ${slug}  ${vttText.length}b  ${aula.titulo}`);
      ok++;
    } catch (e) {
      console.error(`[fail] ${slug}  ${e.message}`);
      fail++;
    }
  }

  await browser.close();
  console.log(`\nDone. ok=${ok} fail=${fail} total=${AULAS.length}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
