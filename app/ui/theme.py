"""Dieter Rams / Teenage Engineering visual tokens and global CSS."""

TOKENS = {
    "bg_canvas": "#EAEAE6",       # Warm bone / anodized aluminum surface
    "bg_panel": "#F5F5F2",        # Elevated clean panel
    "bg_dark": "#161616",         # Matte black viewport / instrument bezel
    "border": "#D1D1CB",          # Crisp hairline divider
    "text_primary": "#161616",    # Matte ink
    "text_muted": "#6B6B65",      # Technical secondary label
    "accent_orange": "#FF5500",   # Teenage Engineering / Braun active action
    "qa_ok": "#15803D",           # Functional QA green
    "qa_warn": "#CA8A04",         # Functional QA amber
    "qa_crit": "#DC2626",         # Functional QA red
}

GLOBAL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

:root {
  --cp-canvas: #EAEAE6;
  --cp-panel: #F5F5F2;
  --cp-dark: #161616;
  --cp-border: #D1D1CB;
  --cp-text: #161616;
  --cp-muted: #6B6B65;
  --cp-orange: #FF5500;
  --cp-ok: #15803D;
  --cp-warn: #CA8A04;
  --cp-crit: #DC2626;
}

body {
  background-color: var(--cp-canvas) !important;
  color: var(--cp-text) !important;
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
  margin: 0;
  padding: 0;
}

.cp-mono {
  font-family: 'JetBrains Mono', ui-monospace, monospace !important;
  letter-spacing: -0.02em;
}

.cp-topbar {
  background-color: var(--cp-panel);
  border-bottom: 1px solid var(--cp-border);
}

.cp-card {
  background-color: var(--cp-panel);
  border: 1px solid var(--cp-border);
  border-radius: 4px;
}

.cp-bezel {
  background-color: var(--cp-dark);
  border: 1px solid #2A2A28;
  border-radius: 4px;
}

.cp-pill-active {
  background-color: var(--cp-orange) !important;
  color: #FFFFFF !important;
}

.cp-step-row {
  border-bottom: 1px solid var(--cp-border);
  transition: background-color 120ms ease;
}

.cp-step-row:hover {
  background-color: #E6E6E0;
}

.cp-step-active {
  background-color: #FFF2EB !important;
  border-left: 3px solid var(--cp-orange) !important;
}
"""
