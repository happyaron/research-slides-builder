# Research Slide Types Reference

Templates following clean visual design principles: white backgrounds, minimal colors, native PowerPoint elements, and proper content page layout.

**Target Audience**: Internal technical experts, Core Developers

**Content Philosophy**: Clarity over brevity. Don't assume prior knowledge. Add contextual annotations. Use narrative structure. Help the audience understand complex ideas.

---

## Layout Constants

All templates target `LAYOUT_16x9` (13.33" × 7.5"). Use these constants for consistent positioning:

```javascript
const LAYOUT = {
  SLIDE_WIDTH: 13.33,
  SLIDE_HEIGHT: 7.5,
  MARGIN: 0.5,
  CONTENT_WIDTH: 12.33,   // SLIDE_WIDTH - 2 * MARGIN
  CONTENT_START_X: 0.5     // Left margin
};
```

---

## Font Selection

Choose fonts based on language setting in `state.json`:

```javascript
function getFont(state, type) {
  const isZhCN = state.language === "zh-CN";
  
  const fonts = {
    header: isZhCN ? "Microsoft YaHei" : "Georgia",
    body: isZhCN ? "Microsoft YaHei" : "Calibri",
    code: isZhCN ? "Noto Sans Mono CJK SC" : "Consolas"
  };
  
  // Fallback chain for CJK
  const cjkFallback = ["Microsoft YaHei", "SimSun", "Noto Sans CJK SC"];
  
  return fonts[type] || fonts.body;
}
```

---

## Content Page Standard Layout

All content slides follow this structure:

```javascript
function standardHeader(slide, title, summary, theme) {
  slide.background = { color: "FFFFFF" };
  
  slide.addText(title, {
    x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
    fontSize: 26, fontFace: theme.headerFont,
    color: "1E293B", bold: true
  });
  
  slide.addText(summary, {
    x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
    fontSize: 14, fontFace: theme.bodyFont,
    color: "64748B", italic: true
  });
}
```

---

## Title Slide

Dark background for visual distinction.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    
    slide.background = { color: "1E293B" };
    
    slide.addText(state.title, {
      x: 0.5, y: 2, w: 12.33, h: 1.2,
      fontSize: 40, fontFace: state.theme.headerFont,
      color: "FFFFFF", bold: true, align: "center"
    });
    
    slide.addText("Author Name | Institution | Date", {
      x: 0.5, y: 3.4, w: 12.33, h: 0.5,
      fontSize: 16, fontFace: state.theme.bodyFont,
      color: "94A3B8", align: "center"
    });
  }
};
```

---

## Section Divider

Minimal design, dark background.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    
    slide.background = { color: "1E293B" };
    
    slide.addText("SECTION TITLE", {
      x: 0.5, y: 2.3, w: 12.33, h: 1,
      fontSize: 36, fontFace: state.theme.headerFont,
      color: "FFFFFF", bold: true, align: "center"
    });
  }
};
```

---

## Concept Explanation (Two-Column)

Title + summary header, diagram left, explanation right.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Self-Attention Mechanism", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("How transformers process all positions in parallel", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 1.4, w: 5.75, h: 3.5,
      fill: { color: "F8FAFC" },
      line: { color: "E2E8F0", width: 1 }
    });
    
    const gridSize = 4;
    const cellSize = 0.7;
    const startX = 1.98;
    const startY = 2.0;
    
    for (let i = 0; i < gridSize; i++) {
      for (let j = 0; j < gridSize; j++) {
        const intensity = Math.random() > 0.5 ? "0066CC" : "CBD5E1";
        slide.addShape(pres.shapes.RECTANGLE, {
          x: startX + j * cellSize,
          y: startY + i * cellSize,
          w: cellSize - 0.05,
          h: cellSize - 0.05,
          fill: { color: intensity, transparency: i === j ? 0 : 60 }
        });
      }
    }
    
    slide.addText("Attention Weights Matrix", {
      x: 0.5, y: 4.6, w: 5.75, h: 0.3,
      fontSize: 11, color: "64748B", align: "center"
    });
    
    slide.addText([
      { text: "Query-Key-Value Computation", options: { bold: true, breakLine: true } },
      { text: "All Q, K, V derived from same input sequence", options: { breakLine: true, bullet: true } },
      { text: "", options: { breakLine: true } },
      { text: "Scaled Dot-Product", options: { bold: true, breakLine: true } },
      { text: "Attention(Q,K,V) = softmax(QKᵀ / √dₖ)V", options: { breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "Parallel Processing", options: { bold: true, breakLine: true } },
      { text: "O(1) sequential ops vs O(n) for RNNs", options: { bullet: true } }
    ], {
      x: 6.75, y: 1.4, w: 6.08, h: 3.8,
      fontSize: 14, fontFace: state.theme.bodyFont, color: "1E293B"
    });
  }
};
```

---

## Concept with Code Snippet

Shows real code from the codebase.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Attention Implementation", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("Actual code from src/attention.py showing the core computation", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 1.4, w: 7.52, h: 2.2,
      fill: { color: "1E293B" }
    });
    
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 2.15, w: 7.52, h: 0.35,
      fill: { color: "374151" }
    });
    
    const codeLines = [
      "def attention(query, key, value):",
      "    scores = torch.matmul(query, key.T)",
      "    scores = scores / math.sqrt(d_k)  # Scale",
      "    weights = F.softmax(scores, dim=-1)",
      "    return torch.matmul(weights, value)"
    ];
    
    codeLines.forEach((line, i) => {
      slide.addText(line, {
        x: 0.65, y: 1.55 + i * 0.35, w: 7.22, h: 0.35,
        fontSize: 11, fontFace: "Consolas",
        color: i === 2 ? "FBBF24" : "E5E7EB"
      });
    });
    
    slide.addText("Source: src/attention.py:45-49", {
      x: 0.5, y: 3.65, w: 7.52, h: 0.25,
      fontSize: 10, color: "64748B"
    });
    
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 8.52, y: 1.4, w: 4.31, h: 2.2,
      fill: { color: "F8FAFC" },
      line: { color: "E2E8F0", width: 1 }
    });
    
    slide.addText([
      { text: "Key Insight", options: { bold: true, breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "The √dₖ scaling (line 3) prevents dot products from growing too large, which would push softmax into low-gradient regions.", options: { breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "Source: Vaswani et al. 2017, §3.2.1", options: { fontSize: 10, color: "64748B" } }
    ], {
      x: 8.67, y: 1.5, w: 4.01, h: 2,
      fontSize: 12, fontFace: state.theme.bodyFont, color: "1E293B"
    });
  }
};
```

---

## Flowchart/Process Diagram

Native PowerPoint shapes for processes.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Request Processing Pipeline", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("How incoming requests flow through the system", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    const nodes = [
      { label: "Request", x: 0.5, y: 2.2, type: "start" },
      { label: "Validate", x: 3.23, y: 2.2, type: "process" },
      { label: "Auth?", x: 5.96, y: 2.2, type: "decision" },
      { label: "Process", x: 8.69, y: 2.2, type: "process" },
      { label: "Response", x: 11.42, y: 2.2, type: "end" }
    ];
    
    const boxW = 1.4;
    const boxH = 0.7;
    
    nodes.forEach((node, i) => {
      let fillColor = "F1F5F9";
      let lineColor = "94A3B8";
      let shape = pres.shapes.RECTANGLE;
      
      if (node.type === "start" || node.type === "end") {
        shape = pres.shapes.ROUNDED_RECTANGLE;
        fillColor = node.type === "start" ? "DBEAFE" : "D1FAE5";
        lineColor = node.type === "start" ? "3B82F6" : "10B981";
      } else if (node.type === "decision") {
        shape = pres.shapes.DIAMOND;
        fillColor = "FEF3C7";
        lineColor = "F59E0B";
      }
      
      slide.addShape(shape, {
        x: node.x, y: node.y, w: boxW, h: boxH,
        fill: { color: fillColor },
        line: { color: lineColor, width: 1 }
      });
      
      slide.addText(node.label, {
        x: node.x, y: node.y, w: boxW, h: boxH,
        fontSize: 12, align: "center", valign: "middle",
        color: "1E293B", fontFace: state.theme.bodyFont
      });
      
      if (i < nodes.length - 1) {
        const nextNode = nodes[i + 1];
        slide.addShape(pres.shapes.LINE, {
          x: node.x + boxW,
          y: node.y + boxH / 2,
          w: nextNode.x - (node.x + boxW),
          h: 0,
          line: { color: "64748B", width: 1.5, endArrowType: "triangle" }
        });
      }
    });
    
    slide.addShape(pres.shapes.LINE, {
      x: 6.66, y: 2.9, w: 0, h: 0.8,
      line: { color: "EF4444", width: 1.5, endArrowType: "triangle" }
    });
    slide.addText("401 Unauthorized", {
      x: 5.86, y: 3.8, w: 1.6, h: 0.4,
      fontSize: 10, color: "EF4444", align: "center"
    });
  }
};
```

---

## Data/Chart Slide

Chart with clean styling and insight callout.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Performance Benchmarks", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("Comparison of inference latency across model sizes", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    slide.addChart(pres.charts.BAR, [{
      name: "Latency (ms)",
      labels: ["Small", "Medium", "Large", "XL"],
      values: [12, 28, 65, 142]
    }], {
      x: 0.5, y: 1.4, w: 8.41, h: 3.3,
      barDir: "col",
      chartColors: ["0066CC"],
      showValue: true,
      dataLabelPosition: "outEnd",
      dataLabelFontSize: 11,
      dataLabelColor: "1E293B",
      catAxisLabelColor: "64748B",
      valAxisLabelColor: "64748B",
      valGridLine: { color: "E2E8F0", size: 0.5 },
      catGridLine: { style: "none" },
      showLegend: false,
      chartArea: { fill: { color: "FFFFFF" } }
    });
    
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 9.41, y: 1.4, w: 3.42, h: 3.3,
      fill: { color: "F8FAFC" },
      line: { color: "E2E8F0", width: 1 }
    });
    
    slide.addText([
      { text: "Key Finding", options: { bold: true, breakLine: true, fontSize: 14 } },
      { text: "", options: { breakLine: true } },
      { text: "XL model is ", options: { breakLine: false } },
      { text: "11.8x slower", options: { bold: true, color: "0066CC", breakLine: false } },
      { text: " than Small, but only 2.1x more accurate.", options: { breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "Recommendation: Medium offers best latency/accuracy tradeoff for production.", options: { breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "Source: Internal benchmarks, 2024-01", options: { fontSize: 10, color: "64748B" } }
    ], {
      x: 9.56, y: 1.5, w: 3.12, h: 3.1,
      fontSize: 12, fontFace: state.theme.bodyFont, color: "1E293B"
    });
  }
};
```

---

## Comparison Table

Native PowerPoint table with clean styling.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Architecture Comparison", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("Trade-offs between RNN, LSTM, and Transformer approaches", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    const tableData = [
      ["Aspect", "RNN", "LSTM", "Transformer"],
      ["Sequential Ops", "O(n)", "O(n)", "O(1)"],
      ["Total Complexity", "O(n·d²)", "O(n·d²)", "O(n²·d)"],
      ["Long-range Deps", "Poor", "Good", "Excellent"],
      ["Parallelizable", "No", "No", "Yes"],
      ["Memory", "Low", "Medium", "High"]
    ];
    
    slide.addTable(tableData.map((row, rowIndex) => 
      row.map((cell, colIndex) => ({
        text: cell,
        options: {
          fill: { color: rowIndex === 0 ? "F9FAFB" : (rowIndex % 2 === 0 ? "FAFAFA" : "FFFFFF") },
          bold: rowIndex === 0 || colIndex === 0,
          fontSize: 12,
          fontFace: state.theme.bodyFont,
          color: "1E293B",
          border: { pt: 0.5, color: "E2E8F0" },
          align: colIndex === 0 ? "left" : "center",
          valign: "middle"
        }
      }))
    ), {
      x: 0.5, y: 1.4, w: 12.33,
      colW: [2.47, 3.29, 3.29, 3.29],
      rowH: 0.5
    });
    
    slide.addText("Source: Vaswani et al. 2017, Table 1", {
      x: 0.5, y: 4.6, w: 12.33, h: 0.3,
      fontSize: 10, color: "64748B"
    });
  }
};
```

---

## Architecture Diagram

Native shapes showing system components.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("System Architecture", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("High-level overview of the inference pipeline", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    const components = [
      { name: "API Gateway", x: 0.5, y: 1.6, w: 2.74, h: 1.2, children: ["Rate Limiting", "Auth"] },
      { name: "Load Balancer", x: 3.83, y: 1.6, w: 2.74, h: 1.2, children: ["Round Robin", "Health Check"] },
      { name: "Inference Cluster", x: 7.16, y: 1.6, w: 3.01, h: 1.2, fill: "DBEAFE", children: ["GPU Pool", "Model Cache"] },
      { name: "Storage", x: 10.76, y: 1.6, w: 2.06, h: 1.2, children: ["S3", "Redis"] }
    ];
    
    components.forEach((comp, i) => {
      slide.addShape(pres.shapes.RECTANGLE, {
        x: comp.x, y: comp.y, w: comp.w, h: comp.h,
        fill: { color: comp.fill || "F8FAFC" },
        line: { color: "94A3B8", width: 1 }
      });
      
      slide.addText(comp.name, {
        x: comp.x, y: comp.y + 0.1, w: comp.w, h: 0.35,
        fontSize: 11, bold: true, align: "center", color: "1E293B"
      });
      
      comp.children.forEach((child, j) => {
        slide.addText("• " + child, {
          x: comp.x + 0.1, y: comp.y + 0.5 + j * 0.3, w: comp.w - 0.2, h: 0.3,
          fontSize: 9, color: "64748B"
        });
      });
      
      if (i < components.length - 1) {
        const next = components[i + 1];
        slide.addShape(pres.shapes.LINE, {
          x: comp.x + comp.w, y: comp.y + comp.h / 2,
          w: next.x - (comp.x + comp.w), h: 0,
          line: { color: "64748B", width: 1.5, endArrowType: "triangle" }
        });
      }
    });
  }
};
```

---

## Summary/Conclusion

Key takeaways with numbered points.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Key Takeaways", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("Summary of findings and recommendations", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    const takeaways = [
      {
        title: "Self-attention enables parallelization",
        detail: "O(1) sequential operations vs O(n) for RNNs, allowing efficient GPU utilization."
      },
      {
        title: "Scaling factor prevents gradient issues",
        detail: "The √d_k normalization keeps softmax in well-behaved gradient regions."
      },
      {
        title: "Trade-off: memory for speed",
        detail: "O(n²) memory complexity limits very long sequences without optimizations."
      }
    ];
    
    takeaways.forEach((item, i) => {
      const y = 1.5 + i * 1.2;
      
      slide.addShape(pres.shapes.OVAL, {
        x: 0.5, y, w: 0.5, h: 0.5,
        fill: { color: "0066CC" }
      });
      slide.addText(String(i + 1), {
        x: 0.5, y, w: 0.5, h: 0.5,
        fontSize: 16, color: "FFFFFF", align: "center", valign: "middle"
      });
      
      slide.addText(item.title, {
        x: 1.2, y, w: 11.63, h: 0.5,
        fontSize: 16, bold: true, color: "1E293B", valign: "middle"
      });
      slide.addText(item.detail, {
        x: 1.2, y: y + 0.5, w: 11.63, h: 0.5,
        fontSize: 13, color: "64748B"
      });
    });
  }
};
```

---

## References

Formatted bibliography with small text.

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("References", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    
    const refs = [
      "[1] Vaswani, A., et al. (2017). Attention Is All You Need. NeurIPS.",
      "[2] Devlin, J., et al. (2019). BERT: Pre-training of Deep Bidirectional Transformers. NAACL.",
      "[3] Brown, T., et al. (2020). Language Models are Few-Shot Learners. NeurIPS.",
      "[4] Internal codebase: src/attention.py, src/transformer.py"
    ];
    
    slide.addText(refs.map((r, i) => ({
      text: r,
      options: { breakLine: i < refs.length - 1 }
    })), {
      x: 0.5, y: 1.2, w: 12.33, h: 4,
      fontSize: 12, fontFace: state.theme.bodyFont, color: "1E293B",
      paraSpaceAfter: 8
    });
  }
};
```

---

## Ending Page

Uses the template's built-in ending layout (`结束页`). **No custom content needed.**

The ending page is automatically appended as the final slide during compilation.
It uses a pre-styled layout from the template (typically "Thank you." centered text
with the template's background theme).

### When Using Template (python-pptx)

```python
def add_ending_slide(prs, layout_map):
    """Add the ending page — pre-styled, no content modification needed."""
    ending_layout = layout_map["ending"]
    if ending_layout is None:
        return None
    return prs.slides.add_slide(ending_layout)
```

### When NOT Using Template (pptxgenjs fallback)

If no template is available, generate a simple ending slide:

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    
    slide.background = { color: "1E293B" };
    
    slide.addText("Thank you.", {
      x: 0, y: 2.5, w: "100%", h: 1.2,
      fontSize: 40, fontFace: state.theme.headerFont,
      color: "FFFFFF", align: "center", valign: "middle"
    });
  }
};
```

### Rules

| Rule | Detail |
|------|--------|
| **No custom content** | The ending slide should NOT contain research content |
| **Automatic** | Added during compilation, not part of the per-slide iteration cycle |
| **Template-first** | Always prefer the template's ending layout over the fallback |
| **No QA needed** | Uses pre-existing template design — skip content/visual QA |

---

## Slide Contract

All slide scripts must export a `render(pres, state)` function:

```javascript
module.exports = {
  render(pres, state) {
    const slide = pres.addSlide();
    slide.background = { color: "FFFFFF" };
    
    slide.addText("Slide Title", {
      x: 0.5, y: 0.3, w: 12.33, h: 0.5, margin: 0,
      fontSize: 26, fontFace: state.theme.headerFont,
      color: "1E293B", bold: true
    });
    slide.addText("Brief summary that doesn't repeat the title", {
      x: 0.5, y: 0.8, w: 12.33, h: 0.4, margin: 0,
      fontSize: 14, fontFace: state.theme.bodyFont,
      color: "64748B", italic: true
    });
    
    // Body content starts at y: 1.4
  }
};
```

### Visual Constants

```javascript
const VISUAL = {
  slideWidth: 13.33,
  slideHeight: 7.5,
  margin: 0.5,
  contentWidth: 12.33,
  contentStartX: 0.5,
  headerY: 0.3,
  summaryY: 0.8,
  bodyY: 1.4,
  
  colors: {
    background: "FFFFFF",
    textPrimary: "1E293B",
    textMuted: "64748B",
    accent: "0066CC",
    codeBg: "1E293B",
    shapeFill: "F8FAFC",
    shapeBorder: "94A3B8",
    tableBorder: "E2E8F0",
    tableHeaderBg: "F9FAFB",
    tableAltRowBg: "FAFAFA"
  },
  
  fonts: {
    titleSize: 26,
    summarySize: 14,
    bodySize: 14,
    codeSize: 11,
    captionSize: 10
  },
  
  // Language-aware font selection
  getFonts(language) {
    if (language === "zh-CN") {
      return {
        header: "Microsoft YaHei",
        body: "Microsoft YaHei", 
        code: "Noto Sans Mono CJK SC",
        fallback: ["SimSun", "Noto Sans CJK SC"]
      };
    }
    return {
      header: "Georgia",
      body: "Calibri",
      code: "Consolas",
      fallback: []
    };
  }
};
```

---

## Using python-pptx with Template

When `template.pptx` is available and user opts to use it, use the layout discovery
and role-based selection described in `SKILL.md` Step 2.

**Key functions** (defined in SKILL.md):

| Function | Purpose |
|----------|---------|
| `discover_template_layouts(prs)` | Scan all masters, map layouts to roles |
| `add_cover_slide(prs, layout_map, ...)` | Cover page with background image |
| `add_content_slide(prs, layout_map)` | Blank canvas for custom content placement |
| `add_ending_slide(prs, layout_map)` | Pre-styled ending page (no content needed) |
| `add_section_slide(prs, layout_map, ...)` | Section divider |

```python
from pptx import Presentation
from pptx.util import Inches, Pt

# Load template and discover layouts
prs = Presentation("template.pptx")
layout_map = discover_template_layouts(prs)

# Add cover slide
add_cover_slide(prs, layout_map, "Presentation Title", "Subtitle")

# Add content slides (blank layout — clean canvas)
slide = add_content_slide(prs, layout_map)
# ... add custom elements to slide ...

# Add ending slide (automatic — no content)
add_ending_slide(prs, layout_map)

prs.save("output.pptx")
```

**CRITICAL**: Use `blank` layout for content pages, NOT `prs.slide_layouts[0]`.
See SKILL.md Step 2 for the full layout discovery logic.

```python
def set_cjk_font(run, font_name="Microsoft YaHei"):
    """Set font with CJK support."""
    run.font.name = font_name
    run.font._element.set(
        '{http://schemas.openxmlformats.org/drawingml/2006/main}altLang',
        'zh-CN'
    )
```
