# Multi-Agent Competitive Intelligence - UI Build Instructions

## Context

You're building the web UI for a production-ready competitive intelligence analyzer that uses LangGraph to orchestrate 5 agents. The backend is complete and works via API endpoints.

**Your job:** Create the FastAPI-served HTML interface using the design system.

---

## What Already Exists

**Backend (Complete):**
- ✅ `api/main.py` - FastAPI with 8 REST endpoints
- ✅ `src/agents/*` - All 5 agents working (Research, Feature Extract, Comparison, Viz, Strategy)
- ✅ `src/graph.py` - LangGraph orchestration
- ✅ Analysis cache with thread-safety
- ✅ Chart generation (matplotlib)

**What You Need to Build:**
- HTML templates for the UI
- FastAPI routes to serve the templates
- Alpine.js interactivity for form submission and polling

---

## Design System

**CRITICAL:** Read and follow `../../design-system/DESIGN_SYSTEM.md`

Key points:
- **Dark mode default** (slate-900 background)
- **Colors:** Use --color-primary (#2563eb), --color-accent (#14b8a6)
- **Typography:** Inter for text, JetBrains Mono for metrics
- **Components:** Use pre-defined button, card, and metric styles
- **Spacing:** Stick to the spacing scale (4, 8, 16, 24, 32px)

---

## Tech Stack for UI

```html
<!-- Use these in templates/base.html -->
<script src="https://cdn.tailwindcss.com"></script>
<script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
```

**No React, no build step. Just:**
- Tailwind CSS (via CDN)
- Alpine.js (for interactivity)
- Jinja2 templates (FastAPI built-in)

---

## Pages to Build

### 1. `templates/base.html` (Layout Template)

**Requirements:**
- Sticky top nav with:
  - Project title: "Competitive Intelligence Analyzer"
  - Links: Home, GitHub
- Dark theme (bg-slate-900, text-slate-100)
- Max width 1280px (max-w-6xl), centered
- Padding: px-6 on mobile, px-8 on desktop
- Block for child content: `{% block content %}{% endblock %}`

**Reference:** Design System > Layout Guidelines, Navigation component

---

### 2. `templates/index.html` (Homepage)

**Layout:**
```
┌─────────────────────────────────────┐
│  Hero Section                       │
│  - H1: "Competitive Intelligence"  │
│  - Subtitle: "AI-powered analysis" │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│  Analysis Form                      │
│  - Company name input               │
│  - "Include visualizations" checkbox│
│  - Submit button (primary)          │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│  Recent Analyses (if any)           │
│  - Grid: 3 cols desktop, 1 mobile  │
│  - Cards with company + score      │
└─────────────────────────────────────┘
```

**Alpine.js Behavior:**
```javascript
x-data="{
  company: '',
  includeViz: true,
  loading: false,
  status: null,

  async submit() {
    this.loading = true;
    const resp = await fetch('/analyze', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        company_name: this.company,
        include_visualizations: this.includeViz
      })
    });

    if (resp.json().status === 'completed') {
      // Already cached, redirect immediately
      window.location.href = `/report/${this.company}`;
    } else {
      // Start polling
      this.pollStatus();
    }
  },

  async pollStatus() {
    const interval = setInterval(async () => {
      const resp = await fetch(`/status/${this.company}`);
      const data = await resp.json();
      this.status = data.status;

      if (data.status === 'completed') {
        clearInterval(interval);
        window.location.href = `/report/${this.company}`;
      } else if (data.status === 'failed') {
        clearInterval(interval);
        this.loading = false;
        alert('Analysis failed. Please try again.');
      }
    }, 2000);
  }
}"
```

**Components to use:**
- Form inputs (Design System > Forms)
- Primary button (Design System > Buttons)
- Project cards (Design System > Cards)

---

### 3. `templates/report.html` (Results Viewer)

**Layout:**
```
┌─────────────────────────────────────┐
│  Company Name (h1)                  │
│  Overall Score: 8.2/10              │
└─────────────────────────────────────┘

┌──────────┬──────────┬──────────────┐
│ $0.0012  │ 5,557    │ 24.1s        │
│ Cost     │ Tokens   │ Duration     │
└──────────┴──────────┴──────────────┘

┌─────────────────────────────────────┐
│  Agent Pipeline                     │
│  ✓ Research Agent    7.2s  $0.0005 │
│  ✓ Feature Extract   3.8s  $0.0002 │
│  ✓ Comparison Agent  6.1s  $0.0003 │
│  ○ Visualization     2.3s  $0.0000 │
│  ✓ Strategy Agent    8.9s  $0.0003 │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│  Charts (if generated)              │
│  - Feature radar chart              │
│  - Overall scores bar chart         │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│  Strategic Insights (markdown)      │
└─────────────────────────────────────┘

[Analyze Another Company] button
```

**Data passed from FastAPI:**
```python
{
  "company_name": "LangChain",
  "total_cost": 0.0012,
  "total_tokens": 5557,
  "total_duration": 24.1,
  "agent_trace": [...],  # List of agent steps
  "visualizations": ["feature_radar.png", "overall_scores.png"],
  "strategic_insights": "# Insights\n\n..."
}
```

**Components to use:**
- Data cards for metrics (Design System > Metrics Display)
- Agent trace (Design System > Agent Trace Display)
- Cards for sections

**Markdown rendering:**
Use a simple approach for markdown insights:
```html
<div class="prose prose-invert max-w-none">
  {{ strategic_insights | safe }}
</div>
```
Or just pre-render markdown to HTML in Python (using `markdown` library).

---

## FastAPI Routes to Add

**Add to `api/main.py`:**

```python
from fastapi import Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

# Add after app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Homepage with analysis form"""
    # Get list of recent analyses
    recent = cache.list_analyses()[:9]  # Latest 9 for 3x3 grid

    return templates.TemplateResponse("index.html", {
        "request": request,
        "recent_analyses": recent
    })

@app.get("/report/{company_name}", response_class=HTMLResponse)
async def view_report(request: Request, company_name: str):
    """Display analysis results"""
    analysis = cache.get(company_name)

    if not analysis or analysis.status != "completed":
        # Redirect back to home if not ready
        return RedirectResponse("/")

    return templates.TemplateResponse("report.html", {
        "request": request,
        "company_name": company_name,
        "total_cost": analysis.total_cost,
        "total_tokens": analysis.total_tokens,
        "agent_trace": analysis.agent_trace,
        "visualizations": analysis.visualizations or [],
        "strategic_insights": analysis.strategic_insights or "",
        "features": analysis.features,
        "comparison_matrix": analysis.comparison_matrix
    })
```

---

## File Structure

```
competitive-intelligence-agent/
├── templates/
│   ├── base.html          # Layout template (you create)
│   ├── index.html         # Homepage (you create)
│   └── report.html        # Results viewer (you create)
├── static/
│   └── styles.css         # Custom CSS if needed (optional)
├── api/
│   └── main.py            # Add template routes here
└── outputs/               # Charts are already here
    └── {company}_{timestamp}/
        ├── feature_radar.png
        └── overall_scores.png
```

---

## Key Implementation Notes

### 1. Serving Charts

Charts are already generated in `outputs/{company}_{timestamp}/`. Serve them via FastAPI:

```python
from fastapi.responses import FileResponse

@app.get("/charts/{company_name}/{filename}")
async def get_chart(company_name: str, filename: str):
    """Serve chart images"""
    # Security: Whitelist allowed filenames
    allowed = ["feature_radar.png", "overall_scores.png", "pricing_tiers.png"]
    if filename not in allowed:
        raise HTTPException(404)

    # Find latest analysis directory
    analysis = cache.get(company_name)
    if not analysis or not analysis.visualizations:
        raise HTTPException(404)

    # Return image
    path = f"outputs/{company_name}_{timestamp}/{filename}"
    return FileResponse(path, media_type="image/png")
```

Then in template:
```html
<img src="/charts/{{ company_name }}/feature_radar.png"
     alt="Feature comparison radar chart"
     class="w-full rounded-lg border border-slate-700">
```

### 2. Loading States

While analysis runs, show progress:
```html
<div x-show="loading && status === 'running'">
  <div class="text-center py-8">
    <svg class="w-12 h-12 mx-auto text-blue-500 animate-spin" ...>
    <p class="mt-4 text-slate-400">Analyzing {{ company }}...</p>
    <p class="text-sm text-slate-500">This takes ~25 seconds</p>
  </div>
</div>
```

### 3. Error Handling

If analysis fails:
```html
<div x-show="status === 'failed'" class="bg-red-900/20 border border-red-500 rounded-lg p-4">
  <p class="text-red-400">Analysis failed. Please try again or contact support.</p>
</div>
```

---

## Testing Checklist

After building, verify:
- [ ] Homepage loads with form
- [ ] Submit triggers analysis (check network tab)
- [ ] Loading state shows while running
- [ ] Redirects to report when done
- [ ] Report page shows all sections
- [ ] Charts display correctly
- [ ] Metrics are formatted properly
- [ ] Agent trace shows timing/costs
- [ ] "Analyze Another" button works
- [ ] Responsive (test mobile, tablet, desktop)
- [ ] Dark mode looks good
- [ ] Matches design system (colors, spacing, fonts)

---

## Screenshots Needed (for Portfolio)

After building, take screenshots:
1. **Homepage** - Form with recent analyses
2. **Report page** - Full analysis with charts
3. **Agent trace** - Close-up of pipeline visualization
4. **Mobile view** - Show responsive design

Save to `screenshots/` directory for README.

---

## Success Criteria

**Minimum:**
- ✅ Homepage with working form
- ✅ Report page displaying all data
- ✅ Alpine.js polling works
- ✅ Charts display
- ✅ Follows design system

**Ideal:**
- ✅ Smooth loading states
- ✅ Error handling
- ✅ Responsive on all sizes
- ✅ Professional polish
- ✅ Great screenshots for portfolio

---

## Questions to Ask If Stuck

1. **"How do I pass data from FastAPI to Jinja2?"**
   → Use `templates.TemplateResponse("template.html", {"request": request, "data": value})`

2. **"How do I make Alpine.js poll an endpoint?"**
   → Use `setInterval()` in an Alpine method, clear with `clearInterval()`

3. **"How do I display markdown?"**
   → Use Python `markdown` library: `markdown.markdown(text)`, then `{{ html | safe }}` in template

4. **"How do I make it responsive?"**
   → Use Tailwind responsive classes: `grid-cols-1 md:grid-cols-2 lg:grid-cols-3`

5. **"The design system says X, but I need Y?"**
   → Follow the design system. If truly needed, ask for clarification.

---

## Timeline

**Suggested breakdown (2-3 hours):**
1. **30 min:** Create base.html + FastAPI template setup
2. **45 min:** Build index.html with form and Alpine.js
3. **45 min:** Build report.html with data display
4. **30 min:** Polish, test, take screenshots

---

**Ready to build! Start with `templates/base.html` and work from there. Reference the design system constantly.**
