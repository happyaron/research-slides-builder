#!/usr/bin/env node
/**
 * Render a single slide from the project's slides/ folder.
 * Usage: node render_slide.js /path/to/project slide-N
 */

const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

async function main() {
  const args = process.argv.slice(2);
  
  if (args.length < 2) {
    console.error("Usage: node render_slide.js <project-path> <slide-name>");
    console.error("Example: node render_slide.js ./my-project slide-5");
    process.exit(1);
  }
  
  const projectPath = args[0];
  const slideName = args[1];
  
  const stateFile = path.join(projectPath, "state.json");
  const slideScript = path.join(projectPath, "slides", `${slideName}.js`);
  const outputFile = path.join(projectPath, "slides", `${slideName}.pptx`);
  
  if (!fs.existsSync(stateFile)) {
    console.error(`Error: state.json not found at ${stateFile}`);
    process.exit(1);
  }
  
  if (!fs.existsSync(slideScript)) {
    console.error(`Error: Slide script not found at ${slideScript}`);
    console.error("Create the slide script first, then run this command.");
    process.exit(1);
  }
  
  const state = JSON.parse(fs.readFileSync(stateFile, "utf-8"));
  
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.author = "Research Slides Builder";
  pres.title = state.title || "Untitled";
  
  const slideModule = require(path.resolve(slideScript));
  
  if (typeof slideModule.render !== "function") {
    console.error(`Error: ${slideScript} must export a render(pres, state) function`);
    process.exit(1);
  }
  
  await slideModule.render(pres, state);
  
  await pres.writeFile({ fileName: outputFile });

  // Same PowerPoint-compat post-processing as compile_deck.js - per-slide .pptx
  // files are sometimes opened in PowerPoint directly, not just via LibreOffice.
  const { spawnSync } = require("child_process");
  const ppScript = path.join(__dirname, "postprocess_pptx.py");
  const res = spawnSync("python3", [ppScript, outputFile], { stdio: "inherit" });
  if (res.error || res.status !== 0) {
    console.error("WARNING: PowerPoint-compat post-processing failed (file still renders in LibreOffice).");
    console.error(`Run manually: python3 ${ppScript} ${outputFile}`);
  }

  console.log(`Rendered: ${outputFile}`);
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
