---
name: "WANDARAYA — Sri Lankan Chat-First Travel AI Design System"
description: "Light-first, warm ivory and deep navy design system for WANDARAYA, a multilingual chat-first multi-agent tourism planning application for Sri Lanka."
---

## Overview

WANDARAYA ("Explore Sri Lanka. Intelligently.") is an intelligent, chat-first, AI-powered multi-agent tourism planning application exclusively designed for Sri Lanka. It unifies context-aware destination discovery, route and budget optimization, group emotional intelligence, and multilingual dynamic replanning inside one collaborative conversation workspace.

The visual direction is **Minimalist & Modern Travel Tech** rooted in a distinctive Sri Lankan identity: a warm, sunlit ivory canvas (`#FFF9F0`) paired with authoritative Deep Navy (`#073B66`), Ocean Blue (`#146C94`), and AI Accent Teal (`#19A7A0`). The interface prioritizes generosity of whitespace, crisp white card surfaces, accessible contrast, outlined iconography, and authentic Sri Lankan photography (Sigiriya, Kandy, Ella, Galle, Weligama, Yala) while avoiding generic tropical clichés, heavy gradients, glassmorphism, or cluttered dashboards.

### Brand Identity & Logo Usage

- **Official Logo:** Always use the uploaded transparent PNG logo (`uploads/navy-w-island-lightbulb-logo-0a6404.png`) across splash, authentication, onboarding, branding headers, and the WANDARAYA AI assistant avatar.
- **Logo Integrity:** Do not modify, recolor, distort, recreate, or alter the aspect ratio of the official logo. Maintain clear space around the mark on light (`#FFFFFF`, `#FFF9F0`, `#DDF5F6`) backgrounds.
- **Single Assistant Identity:** Consumers interact with one unified WANDARAYA assistant in chat, never four disconnected bots or exposed research component numbers.

### Do's and Don'ts

- **Do** keep the chat workspace (`Chats`) as the central collaborative planning surface for both solo travelers and groups.
- **Do** pair semantic status colors with clear icons and plain-language text labels—never rely on color alone.
- **Do** distinguish estimates, mock/demo data, and uncertain context from confirmed facts with source and freshness labels.
- **Don't** introduce unrelated primary brand colors, dark-mode-first themes, excessive gradients, or glassmorphism.
- **Don't** depict unverified availability, live ticket issuance, or completed bookings.

---

## Colors

WANDARAYA uses a **light-first** palette anchored by Deep Navy (`#073B66`) for brand authority and primary actions, Ocean Blue (`#146C94`) for secondary actions and map routes, and AI Accent Teal (`#19A7A0`) paired with Light Cyan (`#DDF5F6`) for AI insights and selected states, all resting on a Warm Ivory (`#FFF9F0`) application canvas.

- **Primary (`#073B66`):** Deep Navy for brand headers, primary buttons, and active navigation states, paired with `#FFFFFF` text.
- **Secondary (`#146C94`):** Ocean Blue for links, secondary buttons, map routes, and interactive accents, paired with `#FFFFFF` text.
- **AI Accent (`#19A7A0`) & Soft Accent (`#DDF5F6`):** Teal for AI assistant highlights, insight icons, and active badges (paired with Dark Navy `#0F172A` text when used as a fill, or `#006A65` when used as text on light surfaces); Light Cyan for selected chips, AI cards, and soft containers.
- **Surfaces:** Warm Ivory (`#FFF9F0`) for page backgrounds, pure White (`#FFFFFF`) for elevated cards, forms, and bottom sheets, and Light Grey (`#E2E8F0`) for subtle 1px dividers.
- **Semantic Status:** Green (`#22C55E` / `#166534` text), Amber (`#F59E0B` / `#92400E` text), and Coral (`#E85D5D` / `#B42318` text) for success, warning, and disruption alerts.

```yaml
colors:
  # Official Brand Tokens (verbatim)
  deep-navy: "#073B66"
  ocean-blue: "#146C94"
  ai-accent: "#19A7A0"
  on-ai-accent: "#0F172A"
  ai-accent-text: "#006A65"
  light-cyan: "#DDF5F6"
  on-light-cyan: "#073B66"
  warm-ivory: "#FFF9F0"
  dark-navy: "#0F172A"
  slate-grey: "#64748B"
  light-grey: "#E2E8F0"
  success: "#22C55E"
  on-success: "#0F172A"
  success-text: "#166534"
  success-container: "#DCFCE7"
  on-success-container: "#166534"
  warning: "#F59E0B"
  on-warning: "#0F172A"
  warning-text: "#92400E"
  warning-container: "#FEF3C7"
  on-warning-container: "#92400E"
  coral: "#E85D5D"
  on-coral: "#0F172A"

  # Semantic UI Roles
  primary: "#073B66"
  on-primary: "#FFFFFF"
  primary-container: "#D2E4FF"
  on-primary-container: "#001C37"
  secondary: "#146C94"
  on-secondary: "#FFFFFF"
  secondary-container: "#C6E7FF"
  on-secondary-container: "#001E2D"
  soft-accent: "#DDF5F6"
  on-soft-accent: "#073B66"
  background: "#FFF9F0"
  on-background: "#0F172A"
  surface: "#FFFFFF"
  on-surface: "#0F172A"
  surface-variant: "#F8FAFC"
  on-surface-variant: "#475569"
  text: "#0F172A"
  muted: "#64748B"
  outline: "#64748B"
  border: "#E2E8F0"
  alert: "#E85D5D"
  on-alert: "#0F172A"
  error: "#E85D5D"
  on-error: "#0F172A"
  error-text: "#B42318"
  error-container: "#FFEDEB"
  on-error-container: "#B42318"

  # Companion Tonal Spreads
  primary-95: "#EAF1FF"
  primary-90: "#D2E4FF"
  primary-30: "#1C4974"
  secondary-95: "#E4F3FF"
  tertiary-95: "#B1FFF8"
  tertiary-40: "#006A65"
  tertiary-30: "#00504C"
```

---

## Typography

WANDARAYA pairs **Urbanist** for expressive, geometric brand headings with **Inter** for crisp, highly legible body text, controls, and data. **Noto Sans Sinhala** provides native script support for Sinhala and code-switched Singlish conversations (with **Noto Sans Tamil** loaded as a conditional fallback when Tamil support is enabled).

- **Brand Wordmark:** Urbanist ExtraBold (800) for the WANDARAYA title and splash identity.
- **Headings:** Urbanist Bold (700) for main page titles (32px / 26px) and Urbanist SemiBold (600) for section subheadings (22px / 18px).
- **Body & UI:** Inter Regular (400) and Medium (500) for chat bubbles, descriptions, and cards (16px / 14px); Inter Medium (500) and SemiBold (600) for buttons and navigation; Inter Regular (400) for labels and captions (12px / 11px).
- **Multilingual Wrapping:** Maintain generous line heights (1.5+ for body) so Sinhala glyphs (`Noto Sans Sinhala`) never clip vertically inside chat bubbles or chips.

```yaml
typography:
  display-brand:
    fontFamily: "Urbanist"
    fontSize: 32px
    fontWeight: 800
    lineHeight: 38px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Urbanist"
    fontSize: 26px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Urbanist"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.15px
  headline-sm:
    fontFamily: "Urbanist"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 21px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Inter"
    fontWeight: 500
    fontSize: 12px
    lineHeight: 16px
    letterSpacing: 0.25px
  sinhala-body:
    fontFamily: "Noto Sans Sinhala"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
```

---

## Layout & Spacing

The layout is built on a strict **4px / 8px spacing grid** optimized for mobile-first Flutter and responsive web execution:

- **Mobile Reference Frame (390 × 844):** Fluid single-column layout with `20px` horizontal page gutters, safe-area awareness, and a persistent five-item bottom navigation bar (`Home`, `Explore`, `Chats`, `Trips`, `Profile`).
- **Chat Workspace:** Compact header with tappable planning stage strip (`Brief → Places → Route → Stays → Review → Ready`), scrollable chronological message stream, and a fixed keyboard-aware composer.
- **Touch Targets:** All interactive controls, buttons, chips, and list rows maintain a minimum `48px` height/touch target (`48–52px` for primary buttons).
- **Tablet & Desktop Traveler:** Adapts at `768px` and `1280px` into a top/side navigation shell with split-pane map/list discovery and side-by-side chat/itinerary drawers.
- **Admin & Research Console (1440 × 1024):** Role-protected desktop workspace with a fixed `240px` sidebar, top breadcrumb bar, and restrained tabular/chart grid.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  page-margin: 20px
  xl: 24px
  2xl: 32px
  section: 48px
  touch-target: 48px
```

---

## Elevation & Depth

WANDARAYA uses **subtle tonal separation and crisp 1px borders** rather than heavy drop shadows or glassmorphism:

- **Base Canvas:** Warm Ivory (`#FFF9F0`) sits at elevation 0.
- **Cards & Inline Chat Cards:** Pure White (`#FFFFFF`) or Light Cyan (`#DDF5F6` for AI assistant cards) with a `1px` `#E2E8F0` border and a soft ambient shadow (`0 2px 8px rgba(7, 59, 102, 0.06)`).
- **Sticky Headers, Bottom Navigation & Sheets:** Pure White (`#FFFFFF`) with a subtle `1px` `#E2E8F0` divider or soft upward shadow (`0 -4px 16px rgba(15, 23, 42, 0.08)`).
- **No Glassmorphism:** Avoid translucent blurred overlays except for small floating back/save icon pills over full-bleed destination photography, where high-contrast dark or solid white backing ensures legibility.

---

## Shapes

Corner radii are consistent across every screen and component to create a friendly, modern, tactile feel:

- **Cards & Inline AI Modules:** `16px` (`lg`)
- **Text Inputs, Selectors & Search Bars:** `12px` (`md`)
- **Modals & Bottom Sheets:** `24px` (`xl`, top corners on bottom sheets)
- **Buttons:** `12px` (`md`) for rectangular primary/secondary actions; `9999px` (`full`) for compact quick-reply pills, filter chips, and avatars.

```yaml
rounded:
  sm: 8px
  DEFAULT: 12px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

---

## Motion & Micro-interaction

Motion is purposeful, calm, and responsive—never decorative or distracting. Every transition respects `prefers-reduced-motion` and animates only `transform` and `opacity`.

- **Interactive Feedback:** Button presses, chip selections, and vote toggles respond within `120ms` (`ease-out`).
- **Sheets & Modals:** Bottom sheets and detail drawers enter smoothly over `260ms` with a decelerating curve and exit in `180ms`.
- **AI Streaming & Stage Updates:** Use calm, restrained pulse/skeleton states rather than fake percentage progress bars.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 160ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
  sheet-expand:
    duration: 280ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

---

## Voice & Content Strategy

- **Tone of Voice:** Warm, clear, helpful, and grounded in Sri Lankan hospitality. Avoid robotic phrasing, academic AI jargon, or overly casual slang.
- **Plain-Language AI Statuses:** Use human-readable stage labels in consumer chat: `Waiting for details`, `Finding suitable places`, `Choose your places`, `Optimizing your route`, `Choose your stays`, `Ready for review`, `Trip confirmed`, `Monitoring trip`, and `Change proposed`.
- **Capitalisation:** Sentence case for headings, buttons, chat prompts, and navigation labels (e.g., `Plan with AI`, `Use this plan`, `Add to trip`).
- **Trust & Transparency:** Clearly label illustrative/demo data (`Demo`), show source and freshness timestamps when available, state uncertainty plainly when weather or schedules are unknown, and always ask for explicit confirmation before applying itinerary or route changes.
- **Formatting:** Format currency in `LKR` by default (e.g., `LKR 120,000`), use local Sri Lankan date/time conventions (`10–14 Jan`), and preserve original Sinhala/Singlish messages with an inline translation toggle.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Chip** → `@components/chip.html` — `chip-action`, `chip-input`, `chip-with-icon`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
