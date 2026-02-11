#!/usr/bin/env node
/**
 * Compile all confirmed slides into a single presentation.
 * Usage: node compile_deck.js /path/to/project
 */

const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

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
  
  if (!state.confirmed_slides || state.confirmed_slides.length === 0) {
    console.error("Error: No confirmed slides to compile");
    console.error("Complete the slide iteration workflow first.");
    process.exit(1);
  }
  
  fs.mkdirSync(outputDir, { recursive: true });
  
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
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
  
  await pres.writeFile({ fileName: outputFile });
  
  console.log();
  console.log(`Compiled ${sortedSlides.length} slides to: ${outputFile}`);
  console.log();
  console.log("Next: Run QA workflow");
  console.log("  python3 -m markitdown output/final.pptx  # Content check");
  console.log("  # Convert to PDF + images for visual QA");
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
