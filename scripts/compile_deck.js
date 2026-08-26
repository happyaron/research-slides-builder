#!/usr/bin/env node
/**
 * Compile all confirmed slides into a single presentation.
 *
 * When a template is configured in state.json, use the python-pptx based
 * compile_deck.py instead — it preserves template themes and layouts.
 *
 * This script is for non-template (pptxgenjs from scratch) compilation.
 *
 * Usage: node compile_deck.js /path/to/project
 */

const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

function postProcessForPowerPoint(pptxPath) {
  // PptxGenJS output (3.x and 4.x) triggers PowerPoint's "needs to be repaired"
  // dialog without this: phantom Content-Types overrides, malformed notesMaster,
  // <p:sp> missing <p:txBody>, <p:bgPr> missing <a:effectLst/>. LibreOffice is
  // lenient and masks all of these. See references/visual-design.md
  // "PptxGenJS PowerPoint Compatibility" and PptxGenJS issues #1441/#1442/#1444/#1449.
  const { spawnSync } = require("child_process");
  const script = path.join(__dirname, "postprocess_pptx.py");
  const res = spawnSync("python3", [script, pptxPath], { stdio: "inherit" });
  if (res.error || res.status !== 0) {
    console.error("WARNING: PowerPoint-compat post-processing failed - the file will");
    console.error("open in LibreOffice but may be rejected by PowerPoint.");
    console.error(`Run manually: python3 ${script} ${pptxPath}`);
  }
}

function addEndingSlide(pres, state) {
  const slide = pres.addSlide();
  // Use the theme's primary color so the ending page matches the cover
  const bgColor = (state.theme && state.theme.palette && state.theme.palette[0]) || "1E293B";
  slide.background = { color: bgColor };

  const fontFace = state.theme ? state.theme.headerFont : "Georgia";

  slide.addText("Thank you.", {
    x: 0, y: 2.5, w: "100%", h: 1.2,
    fontSize: 40, fontFace,
    color: "FFFFFF", align: "center", valign: "middle"
  });
}

async function main() {
  const args = process.argv.slice(2);

  if (args.length < 1) {
    console.error("Usage: node compile_deck.js <project-path>");
    console.error("Example: node compile_deck.js ./my-project");
    process.exit(1);
  }

  const projectPath = args[0];
  const stateFile = path.join(projectPath, "state.json");
  const outputDir = path.join(projectPath, "output");
  const outputFile = path.join(outputDir, "final.pptx");

  if (!fs.existsSync(stateFile)) {
    console.error(`Error: state.json not found at ${stateFile}`);
    process.exit(1);
  }

  const state = JSON.parse(fs.readFileSync(stateFile, "utf-8"));

  if (state.template) {
    console.error("Error: Template-based projects should use compile_deck.py (python-pptx)");
    console.error("  python3 scripts/compile_deck.py " + projectPath);
    console.error("This preserves template themes, layouts, and the ending page.");
    process.exit(1);
  }

  if (!state.confirmed_slides || state.confirmed_slides.length === 0) {
    console.error("Error: No confirmed slides to compile");
    console.error("Complete the slide iteration workflow first.");
    process.exit(1);
  }

  fs.mkdirSync(outputDir, { recursive: true });

  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.author = "Research Slides Builder";
  pres.title = state.title || "Untitled";

  const sortedSlides = [...state.confirmed_slides].sort((a, b) => a.id - b.id);

  for (const slideInfo of sortedSlides) {
    const scriptPath = path.join(projectPath, slideInfo.script);

    if (!fs.existsSync(scriptPath)) {
      console.error(`Warning: Script not found for slide ${slideInfo.id}: ${scriptPath}`);
      continue;
    }

    const slideModule = require(path.resolve(scriptPath));

    if (typeof slideModule.render !== "function") {
      console.error(`Warning: ${scriptPath} missing render(pres, state) function`);
      continue;
    }

    await slideModule.render(pres, state);
    console.log(`Added slide ${slideInfo.id}: ${slideInfo.title}`);
  }

  const hasEndingInOutline = (state.outline || []).some(s => s.section === "_ending");
  if (hasEndingInOutline) {
    addEndingSlide(pres, state);
    console.log("Added ending slide");
  }

  await pres.writeFile({ fileName: outputFile });

  postProcessForPowerPoint(outputFile);

  const totalSlides = sortedSlides.length + (hasEndingInOutline ? 1 : 0);
  console.log();
  console.log(`Compiled ${totalSlides} slides to: ${outputFile}`);
  console.log();
  console.log("Next: Run QA workflow");
  console.log("  python3 -m markitdown output/final.pptx  # Content check");
  console.log("  # Convert to PDF + images for visual QA");
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
