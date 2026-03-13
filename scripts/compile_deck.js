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

const path = require("path");
const { spawnSync } = require("child_process");

function runValidation(projectPath, mode) {
  const validateScript = path.join(__dirname, "validate_state.py");
  const result = spawnSync("python3", [validateScript, "--mode", mode, "--json", projectPath], {
    encoding: "utf-8",
  });
  const output = result.stdout || result.stderr;
  const parsed = JSON.parse(output);
  return { parsed, status: result.status ?? 0 };
}

async function main() {
  const args = process.argv.slice(2);

  if (args.length < 1) {
    console.error("Usage: node compile_deck.js <project-path>");
    console.error("Example: node compile_deck.js ./my-project");
    process.exit(1);
  }

  const projectPath = args[0];
  const { parsed: result } = runValidation(projectPath, "compile_js");
  for (const group of ["notes", "repairs", "warnings"]) {
    for (const entry of result[group] || []) {
      console.log(`${entry.severity.toUpperCase()}: [${entry.code}] ${entry.message}`);
    }
  }
  if (result.blockers && result.blockers.length > 0) {
    for (const entry of result.blockers) {
      console.error(`BLOCKER: [${entry.code}] ${entry.message}`);
      if (entry.action) {
        console.error(`  Action: ${entry.action}`);
      }
    }
    process.exit(1);
  }

  const compileScript = path.join(__dirname, "compile_artifact_deck.py");
  const compile = spawnSync("python3", [compileScript, projectPath], { encoding: "utf-8" });
  if (compile.stdout) process.stdout.write(compile.stdout);
  if (compile.stderr) process.stderr.write(compile.stderr);
  process.exit(compile.status ?? 0);
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
