#!/usr/bin/env node

const { spawnSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");

function runValidation(projectPath) {
  const validateScript = path.join(__dirname, "validate_state.py");
  const result = spawnSync("python3", [validateScript, "--mode", "general", "--json", projectPath], {
    encoding: "utf-8"
  });
  const output = result.stdout || result.stderr;
  return JSON.parse(output);
}

function parseSlideId(slideName) {
  const match = /^slide-(\d+)$/.exec(slideName);
  return match ? Number.parseInt(match[1], 10) : null;
}

function updateTodoStatuses(todos, slideId, statusByKind) {
  for (const todo of todos) {
    if (todo.slide_id !== slideId) continue;
    if (statusByKind[todo.kind]) {
      todo.status = statusByKind[todo.kind];
    }
  }
}

function persistWorkflow(projectPath, workflow) {
  const workflowFile = path.join(projectPath, "workflow.json");
  fs.writeFileSync(workflowFile, JSON.stringify(workflow, null, 2));
}

async function main() {
  const args = process.argv.slice(2);
  
  if (args.length < 2) {
    console.error("Usage: node render_slide.js <project-path> <slide-name>");
    console.error("Example: node render_slide.js ./my-project slide-5");
    process.exit(1);
  }
  
  const projectPath = args[0];
  const slideName = args[1];
  const slideId = parseSlideId(slideName);
  const slideScript = path.join(projectPath, "slides", `${slideName}.js`);
  const outputFile = path.join(projectPath, "slides", `${slideName}.pptx`);

  const result = runValidation(projectPath);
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

  const state = result.state;
  const workflow = result.workflow;
  const wip = workflow.wip;

  if (!fs.existsSync(slideScript)) {
    console.error(`Error: Slide script not found at ${slideScript}`);
    console.error("Create the slide script first, then run this command.");
    process.exit(1);
  }

  if (slideId !== null && wip && wip.slide_id === slideId) {
    const allowedPhases = new Set(["generate", "render", "qa", "confirm", "revise"]);
    if (!allowedPhases.has(wip.phase)) {
      console.error(`Error: Slide ${slideId} is in phase '${wip.phase}' and is not ready to render.`);
      console.error("Recovery action: complete the earlier workflow steps before rendering.");
      process.exit(1);
    }
  } else if (slideId !== null && wip && wip.slide_id !== slideId) {
    console.warn(`Warning: workflow is focused on slide ${wip.slide_id}, but rendering ${slideId} anyway.`);
  }
  
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.author = "Research Slides Builder";
  pres.title = state.title || "Untitled";
  
  const slideModule = require(path.resolve(slideScript));
  
  if (typeof slideModule.render !== "function") {
    console.error(`Error: ${slideScript} must export a render(pres, state) function`);
    process.exit(1);
  }
  
  await slideModule.render(pres, state);
  
  await pres.writeFile({ fileName: outputFile });

  if (slideId !== null) {
    workflow.current_slide_id = slideId;
    workflow.artifacts = workflow.artifacts || {};
    workflow.artifacts[`slide-${slideId}`] = {
      ...(workflow.artifacts[`slide-${slideId}`] || {}),
      script: path.join("slides", `${slideName}.js`),
      rendered_pptx: path.join("slides", `${slideName}.pptx`),
      preview_pdf: workflow.artifacts[`slide-${slideId}`]?.preview_pdf || null,
      preview_images: workflow.artifacts[`slide-${slideId}`]?.preview_images || [],
      qa_report: workflow.artifacts[`slide-${slideId}`]?.qa_report || null
    };

    if (wip && wip.slide_id === slideId) {
      if (wip.phase === "generate" || wip.phase === "render" || wip.phase === "revise") {
        wip.phase = "qa";
        wip.last_checkpoint = "render_complete";
      }
      workflow.resume = {
        source: "todo",
        todo_id: `slide-${slideId}-qa`,
        message: `Run QA for slide ${slideId} before confirmation.`
      };
      updateTodoStatuses(workflow.todos || [], slideId, {
        generate: "completed",
        render: "completed",
        qa: "in_progress",
        confirm_commit: "pending"
      });
    }

    persistWorkflow(projectPath, workflow);
  }
  
  console.log(`Rendered: ${outputFile}`);
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
