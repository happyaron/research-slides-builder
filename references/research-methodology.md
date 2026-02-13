# Research Methodology

Content philosophy, research rigor principles, and deep research workflows for slide content development.

---

## Content Design Philosophy

### Core Principle: Clarity Over Brevity

**Prioritize helping the audience understand complex ideas over being concise.**

| Principle | Requirement |
|-----------|-------------|
| **No assumed knowledge** | Don't assume the audience knows jargon, acronyms, or context. Define terms on first use. |
| **Contextual annotations** | Add explanatory notes, tooltips, or side comments that clarify WHY something matters. |
| **Narrative structure** | Build understanding progressively. Each slide should connect to the previous and lead to the next. |
| **Helpful > Concise** | If a longer explanation helps understanding, use it. Don't sacrifice clarity for bullet-point brevity. |

### Practical Guidelines

#### 1. Define Before Using

```
BAD:  "Use RLHF to align the model"
GOOD: "Use RLHF (Reinforcement Learning from Human Feedback) to align the model
       — a technique where human preferences guide the training process"
```

#### 2. Add "Why It Matters" Context

```
BAD:  "Attention complexity is O(n²)"
GOOD: "Attention complexity is O(n²)
       → This means doubling sequence length quadruples compute cost
       → Practical limit: ~4K tokens without optimization"
```

#### 3. Use Narrative Bridges

Each slide should answer: "Why are we looking at this now?"

```
Slide 3: "Now that we understand the RNN bottleneck (sequential processing),
          let's see how Transformers solve this..."

Slide 4: "The key innovation is self-attention. Here's how it works..."

Slide 5: "But self-attention alone isn't enough. We also need..."
```

#### 4. Annotate Diagrams and Code

Don't let visuals speak for themselves. Add callouts:

```javascript
// In diagram: Add text annotations pointing to key parts
slide.addText("← This is where the bottleneck occurs", {
  x: 4.5, y: 2.3, w: 3, h: 0.3,
  fontSize: 11, color: "64748B", italic: true
});

// In code: Add comments explaining non-obvious lines
const codeWithAnnotations = `
scores = torch.matmul(query, key.T)
scores = scores / math.sqrt(d_k)  # ← Scaling prevents gradient vanishing
weights = F.softmax(scores, dim=-1)  # ← Convert to probability distribution
`;
```

#### 5. Progressive Complexity

Structure content to build understanding:

| Slide Position | Content Type |
|----------------|--------------|
| Early | High-level intuition, analogies, "what" |
| Middle | Mechanisms, details, "how" |
| Late | Nuances, edge cases, "why it matters" |

### Content Depth Checklist

Before finalizing each slide, verify:

- [ ] Would someone unfamiliar with this topic understand it?
- [ ] Are all acronyms and jargon explained?
- [ ] Is there a "so what?" — why does this matter?
- [ ] Does this connect to what came before and what comes next?
- [ ] Are diagrams and code annotated, not just shown?

---

## Research Rigor Principles

This skill prioritizes **verified facts over convenient assumptions**.

### Core Principles

| Principle | Requirement |
|-----------|-------------|
| **Deep Research** | Dig into codebases, documentation, and sources. Never guess when you can verify. |
| **Honest Facts** | Prefer verified information over easier conjecture. Flag uncertainty explicitly. |
| **Rich Context** | Add relevant supporting information to explain ideas fully. |
| **Source Tracking** | Document where each claim comes from. Store in `state.json`. |
| **Derivation Transparency** | Show how conclusions were reached. Include reasoning chains. |

### Research Before Content

**NEVER propose slide content without first researching the topic.**

For each slide topic, before proposing content:

1. **Identify claims** - What facts/assertions will this slide make?
2. **Research each claim** - Use agents and tools to verify
3. **Document sources** - Record where information came from
4. **Flag uncertainties** - Mark anything that couldn't be fully verified

### Verification Hierarchy

| Source Type | Trust Level | Action |
|-------------|-------------|--------|
| Primary source (code, paper, official docs) | High | Use directly, cite |
| Secondary source (tutorial, blog) | Medium | Cross-reference with primary |
| Memory/training data | Low | **Must verify** before using |
| Conjecture/inference | Lowest | Flag explicitly, seek verification |

**Default stance**: "I don't know until I verify."

---

## Deep Research Workflows

### When to Trigger Deep Research

| Slide Content | Research Depth |
|---------------|----------------|
| Opinion/recommendation | Light - state assumptions clearly |
| General concepts | Medium - verify key claims |
| Specific numbers/stats | Heavy - find primary source |
| Comparisons/benchmarks | Heavy - verify both sides |
| Code behavior | Heavy - read actual implementation |
| Historical claims | Heavy - find original source |

### Research Agent Selection

```typescript
// CODEBASE EXPLORATION - How does our code work?
task(subagent_type="explore", run_in_background=true, load_skills=[],
  description="Find X implementation",
  prompt="I need to verify [specific claim about codebase]. Find the actual implementation and confirm [specific detail]."
)

// EXTERNAL DOCUMENTATION - How does library/framework work?
task(subagent_type="librarian", run_in_background=true, load_skills=[],
  description="Verify X from docs",
  prompt="Find official documentation for [library/framework]. Verify [specific claim] and find the authoritative source."
)

// ACADEMIC/PAPER RESEARCH - Original source for concepts
task(subagent_type="librarian", run_in_background=true, load_skills=[],
  description="Find original paper for X",
  prompt="Find the original paper or authoritative source for [concept]. I need to verify [specific claim] and cite properly."
)

// COMPARATIVE ANALYSIS - Verify both sides of comparison
task(subagent_type="explore", run_in_background=true, load_skills=[],
  description="Compare X vs Y",
  prompt="I'm comparing [X] and [Y]. Find evidence for both sides. I need verified facts, not opinions."
)
```

### Verification Patterns

#### Pattern 1: Numerical Claims
```
Claim: "Transformers are 10x faster than RNNs"

Verification steps:
1. Find the original benchmark source
2. Check methodology (what hardware? what task?)
3. Look for contradicting evidence
4. Document nuances and conditions

Result: "Transformers achieve 10x speedup on [specific task] per [source], 
        but this varies by sequence length (see Table 3)"
```

#### Pattern 2: Implementation Claims
```
Claim: "Our system uses lazy loading for images"

Verification steps:
1. Find the actual image loading code
2. Trace the execution path
3. Confirm lazy loading is actually implemented
4. Note any conditions or exceptions

Result: "Lazy loading confirmed in src/images/loader.ts:45-67,
        triggered when images are below viewport (IntersectionObserver)"
```

#### Pattern 3: Conceptual Claims
```
Claim: "Attention allows the model to focus on relevant parts"

Verification steps:
1. Find authoritative definition
2. Understand the mechanism (not just the analogy)
3. Note limitations of the analogy
4. Add precision to vague language

Result: "Attention computes weighted sum where weights depend on 
        query-key similarity (Vaswani 2017). 'Focus' is metaphorical - 
        all positions contribute, but with different weights."
```

### Handling Uncertainty

When full verification isn't possible:

```markdown
## Slide 7: Performance Claims

**Verified claims**:
- Architecture uses O(n^2) attention [Source: code + paper]

**Partially verified**:
- "State of the art on benchmark X" 
  - Found 2023 paper showing SOTA
  - NOT VERIFIED: whether newer work has surpassed
  - Recommendation: Add date qualifier "As of 2023..."

**Unverified (flagged)**:
- Exact memory footprint numbers
  - No authoritative source found
  - Recommendation: Run actual measurement OR omit
```

Present uncertainty honestly to user:
```
I couldn't fully verify the memory footprint claim. Options:
1. Run actual measurement (I can do this if you have the environment)
2. Omit the specific number, use qualitative description
3. Cite the unverified source with caveat

Which approach do you prefer?
```
