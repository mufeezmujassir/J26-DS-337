# WANDARAYA — V3 Chat-First Complete UI/UX Master Prompt for Google Stitch

## 1. Role and deliverable
Act as a senior product designer, mobile UX architect and design-system specialist. Design WANDARAYA, an intelligent Sri Lankan tourism assistant, as a complete high-fidelity, interconnected product, not a landing page or a collection of unrelated concepts. Generate individual named screens, reusable components, navigation flows and interaction states. Prioritize a Flutter-ready mobile tourist application (390 × 844 reference frame; adapt to Android and iOS), then responsive tablet/web traveler layouts and a separate desktop administration/research console (1440 × 1024). Use realistic but clearly illustrative data. Do not claim live availability, measured model accuracy or implemented features from mockups. Generate in batches if necessary, preserving the same tokens and component library throughout.

## 2. Product scope
WANDARAYA integrates four research capabilities in one seamless experience:
1. Context-Aware Recommendation Agent with Multi-Agent Orchestration: semantic content-based destination retrieval from a hybrid structured/vector tourism knowledge base, followed by query-time reranking using weather, time of day, Poya/holidays, seasonality and group emotion.
2. Transportation and Route Optimization Agent: route alternatives, public/private transport, travel time, estimated costs, budget constraints and route optimization.
3. Emotional Intelligence and Group Decision Agent: consent-based conversational sentiment/emotion inference, group preferences, intent, disagreements and consensus support.
4. Multilingual Onboarding and Dynamic Replanning Agent: English, Sinhala and code-switched/Singlish input, progressive preference elicitation, language detection, translation, vibe-to-destination mapping, disruption detection and intent-preserving replanning.

The user should experience one assistant, not four disconnected applications. Use friendly labels instead of research jargon. Admin/research console is a proposed supporting interface, not a fifth research component. Booking guidance is informational; do not invent checkout, payment, ticket issuance or confirmed reservations. Tamil, social sign-in, push notifications and external messaging integrations are optional extensions only if supported by the implementation.

## 3. Brand and design tokens
| Token | Hex | Usage |
|---|---|---|
| primary | #073B66 | Brand, headings, main actions |
| secondary | #146C94 | Links, secondary actions, map routes |
| ai-accent | #19A7A0 | AI insights, icons, highlights |
| soft-accent | #DDF5F6 | Selected chips, insight backgrounds |
| background | #FFF9F0 | Warm ivory page canvas |
| alert | #E85D5D | Disruption indicators, sparing accents |
| surface | #FFFFFF | Cards, forms, sheets |
| text | #0F172A | Proposed readable body text |
| muted | #64748B | Proposed secondary text |
| border | #E2E8F0 | Proposed subtle borders |
| success-text | #166534 | Accessible success labels |
| warning-text | #92400E | Accessible warning labels |
| error-text | #B42318 | Accessible error labels |

Keep original seven brand colors unchanged; additional semantic colors support accessibility. Centralize all tokens; no hardcoded per-screen palettes. Use white text on navy primary buttons, dark text on light teal/cyan, and verify contrast before using teal or coral for text. Light theme first. Urbanist headings (32/26/22/18), Inter body (16/14/12), Noto Sans Sinhala fallback. 4/8-point spacing grid, 20px mobile gutters, 16px card radius, 12px inputs, 24px sheets, 48–52px controls, restrained elevation. Use consistent outlined icons, not emoji as primary navigation. Authentic Sri Lankan photography: Sigiriya, Ella, Galle, Yala, coastal towns, cultural sites, hill country. Avoid generic tropical stock, excessive gradients, glassmorphism, tiny text, and dashboard clutter. Use the uploaded official transparent PNG lightbulb/W/Sigiriya/palm/route logo unchanged; preserve aspect ratio, colors and clear space. Do not redraw it or use a replacement logo. Use Noto Sans Tamil only if Tamil support is enabled. Use Urbanist Bold/SemiBold for headings and Inter Regular/Medium/SemiBold for body, controls and navigation.

## 4. Information architecture
Mobile bottom navigation: Home, Explore, Chats, Trips, Profile. Chats replaces Chats as the primary collaborative workspace; do not add a competing assistant tab. Keep five tabs consistent. Explore contains three tabs: Places, Ready-made trips and Shared plans (proposed). Trips contains the user’s own Drafts, Upcoming, Active and Completed plans, including saved copies of ready-made itineraries. Saved places and saved trip templates are distinct collections. Group features live within Chats and Trips; notifications accessible from Home. Contextual back navigation, preserved scroll and filters, safe areas, keyboard-aware chat composer. Full-screen maps and active-trip mode may temporarily hide tabs with an obvious exit. Desktop traveler view uses the same destinations and actions with a sidebar or top navigation and split map/list layouts. Admin uses a separate role-protected sidebar.

## 4A. NON-NEGOTIABLE: Chat-first operating model (overrides any conflicting legacy screen wording)
The central product is a multi-user travel planning conversation, not a form-driven itinerary generator or four separate AI chatbots. A solo chat uses the same workflow with one traveler. Group travelers communicate directly with each other in their own languages. One visible WANDARAYA assistant participates in the same conversation. All core planning, questions, recommendations, selections, optimization, accommodation decisions and replanning are initiated and resolved in chat. Full-screen maps, comparison views, place details and editing sheets are contextual drill-downs opened from chat cards, not mandatory separate workflows. Explore and Profile remain independent browsing/account surfaces; adding a place or shared plan sends it into a planning chat.

### Agent orchestration and decision gates
1. Group owner creates a trip chat and invites travelers by link/code; participants join, choose their display language, and set optional emotion-analysis consent individually. Solo users start a personal trip chat.
2. Travelers discuss plans naturally. The assistant can be explicitly triggered by @WANDARAYA, a Plan trip button, or supported detected planning intent. Do not have the bot interrupt every message. Component 3 processes eligible consented conversation messages incrementally in the background, deriving tentative group interests, intent, sentiment/vibe and disagreements. Component 4 detects languages and normalizes input into a configurable common processing language (English as the proposed default); preserve original text, attribution and translation uncertainty. Participants can view translations and originals and correct misunderstood meaning. The assistant responds in each viewer's preferred supported language where feasible. Do not expose private per-person emotion labels.
3. On trigger, Component 4 collects and validates missing information: origin, dates/duration, travelers, budget and whether total/per person, transport preference, interests, must-visit stops, pace, relevant accessibility constraints, accommodation preferences and nights if applicable. Ask only missing or conflicting essential questions, inline in the same chat; allow typed replies or quick choices. Distinguish required from optional, don't force inferred preferences, and remember already supplied facts. Unknown or contradictory data remains visibly unresolved; do not fabricate defaults. Show an editable trip brief with source attribution to explicit messages where appropriate. The group confirms this brief or corrects it.
4. The coordinator invokes Component 1 with validated constraints and Component 3's eligible aggregate group signals. Component 1 retrieves candidates and applies its five context dimensions: weather, time of day, Poya/holiday, seasonality and group emotion. Filter hard constraints, rank feasible candidates, explain recommendations and offer alternatives. If emotion data is absent/declined, proceed using explicit preferences and other context. Display place cards with image, reason, district, indicative cost, duration, context caveats and Select/Skip/Details. Group members shortlist, propose replacements and vote if needed. The authorized decision maker or agreed group policy explicitly finalizes destinations. AI suggestions never equal group approval.
5. Only after destination selection is confirmed, trigger Component 2 to optimize routes and sequence the selected places across days, using origin/end point, transport, time windows, opening hours, duration, budget and locked stops. Compare feasible options by distance, time, cost and tradeoffs. If selected stops cannot fit, explain the conflict in chat and request approval to remove, substitute, extend or change constraints; never silently drop a place. Travelers select the transport/route option and confirm the optimized draft. A preliminary feasibility check may happen during recommendations, but the final route follows explicit place selection.
6. For each overnight stay implied by the optimized route, suggest suitable accommodation options near the day's end or next day's start, considering cost, group size, room needs, location, travel time and explicit preferences. Display night-by-night cards in chat with check-in/out date, area, indicative nightly and total price, room configuration if known, source and freshness. Compare hotels/guesthouses/homestays; select one per night, reuse a property for consecutive nights, choose own lodging, or explicitly skip/not needed. Day trips require no accommodation. Never claim availability or booking unless actually verified; external links informational only. Revalidate route and total budget after lodging changes, show impact and reconfirm if material.
7. Assemble the complete itinerary with approved destinations, optimized route, transport legs, nightly lodging choices, activities, time windows, breaks and itemized estimated budget. Provide chat-based review, change request and explicit final confirmation. Save a versioned plan to Trips. Group approval rules are visible and enforced; do not invent a mandatory majority rule. Keep draft vs finalized vs active distinct. Share/export only an authorized, sanitized itinerary snapshot; never include raw group messages or emotion analysis by default.
8. Component 4 monitors supported context sources at configured intervals before/during travel (weather, closure, transport disruption, holiday changes and new group instructions); show last checked, next check if known, monitoring paused/offline/stale states. No invented real-time coverage. When a material change is detected, post a disruption message in the original trip chat, with affected stops, source and uncertainty. Collect missing details using multilingual interaction. Request Component 1+3 for suitable replacement places when needed and Component 2 to reoptimize remaining legs and accommodation impacts. Preserve completed/locked stops, unchanged constraints and the last approved plan. Present before/after, cost/time changes, lodging effects and accept/reject controls. Apply only after authorization; rejected or failed changes leave the existing itinerary intact. Continue monitoring according to configured policy. If a source is unavailable, state what cannot be checked.

### Chat workspace design contract
- Header: group avatar/name, members, trip status, pinned plan, overflow. Under it a compact tappable planning stage strip: Brief → Places → Route → Stays → Review → Ready; show only current/next on narrow screens. Active trips show monitoring status and next stop instead.
- Message stream: human sender name/avatar, timestamp, reply context, original/translated toggle, own messages right and others left; distinct assistant avatar using supplied logo, soft cyan assistant cards, neutral system events, chronological order. Unread divider, jump to latest, pinned brief and plan; do not flood chat with background processing.
- Composer: text, send, @ mention, optional attachment/voice only if supported, quick trigger button, keyboard-safe layout; disable duplicate agent requests without blocking human chat. Show pending/sent/failed message delivery and retry; preserve draft. Show processing stages and cancel/retry without fake percentages or internal reasoning.
- Inline cards: missing fields, trip brief, group preference summary, recommendations, shortlist, voting, route, night lodging, budget, itinerary, disruption, replan comparison and final approval. Each card shows author/stage, state (draft/awaiting selection/approved/superseded), actions and version where relevant. Older cards remain readable but obsolete actions disabled. Details expand into accessible sheets or screens; return to exact scroll position. Show selected count and explicit confirmation rather than treating tapping a card as final approval.
- Permissions: proposed owner/editor/member/viewer roles where supported; show who can finalize, invite and share. Show concurrent edit conflict and refresh; new messages during processing do not silently overwrite the approved brief. Re-run only impacted stages after changes and flag downstream selections for review.
- Use plain-language visible statuses: Waiting for details, Finding suitable places, Choose your places, Optimizing your route, Choose your stays, Ready for review, Trip confirmed, Monitoring trip, Change proposed. One assistant identity, no component numbers in consumer chat; component mapping may appear in authorized research console.

### Explore and community sharing contract
Explore tabs: Places / Ready-made trips / Shared plans (proposed public or link-authorized catalogue). Shared plans are itineraries explicitly published by consenting owners under appropriate group sharing rules; no private chat exposure. Show author display name only if authorized, title, cover, duration, route, stop count, indicative budget, date last updated, visibility and report action. Save/bookmark, preview days and map, share authorized link, and Use this plan to create an independent draft in a new/existing chat. Revalidate dates, context, routes and lodging; do not copy another user's private preferences, contacts or raw conversation. Users can publish an approved plan, preview exactly what is shared, choose private/link-only/public if supported, revoke sharing and manage their published plans. No fabricated community statistics, reviews or engagement. If public publishing is unsupported, design link-only sharing as the fallback.

## 5. Screen inventory — generate every numbered screen as a distinct frame
### A. Authentication and entry
- A01 Splash: centered wordmark, restrained brand motif, ivory background, loading state.
- A02 Welcome: Sri Lanka landscape, value proposition, Get started, Sign in, language selector.
- A03 Language selection: English, සිංහල, automatic detection for mixed-language input; preview and continue.
- A04 Login: email, password, visibility toggle, remember session if supported, forgot password, sign up; validation and loading.
- A05 Register: name, email, password, confirm password, terms/privacy acknowledgement; no forced research consent.
- A06 Email verification: code or link flow according to auth implementation, resend and change email.
- A07 Forgot password: email entry and neutral confirmation.
- A08 Reset password: new password, requirements, success and return to login.
- A09 Permissions: location and notifications requested separately, clear purpose, skip and manual location fallback.
- A10 Session expired: preserve safe draft, sign in again.

### B. Multilingual intelligent onboarding (Component 4)
- B01 Onboarding introduction: chat-based or guided setup, progress indicator, skip optional questions.
- B02 Conversational language detection: example mixed Sinhala/English input, detected language, editable interpretation.
- B03 Travel intent: solo, couple, family, friends, group; purpose and vibe chips.
- B04 Interests: multi-select nature, beaches, culture, wildlife, adventure, food and more.
- B05 Dates and duration: flexible dates, date range, day count, starting location.
- B06 Budget: LKR default, optional currency display, total/per-person distinction, flexible or strict limit.
- B07 Travel preferences: pace, transport modes, accommodation preferences, accessibility and dietary needs (optional).
- B08 Mood/vibe: relaxing, adventurous, cultural, scenic, social; allow skip and manual correction.
- B09 AI extracted preferences: editable summary, uncertain fields flagged for clarification, original input accessible.
- B10 Consent: separate optional research participation and emotion analysis consent, explain data use and withdrawal.
- B11 Completion: personalized welcome, suggested first trip, Explore or Plan a trip.

### C. Home and discovery (Component 1)
- C01 Home: greeting, current/selected location, notification bell, hero search, AI planning CTA, continue trip, contextual recommendations, category rail, upcoming events, Explore places and Ready-made trips shortcuts, featured itineraries and resume planning.
- C02 Explore: segmented Places / Ready-made trips / Shared plans tabs, contextual search, categories, filter/sort, list/map toggle for places, destination cards with image, location, reason, estimated duration and save action. Preserve independent filters and scroll position across tabs.
- C03 Search input: recent searches, suggestions, natural language examples, clear history.
- C04 Search results: result count, filters, relevance sort, loading/empty/error variants.
- C05 Category directory: all 18 categories listed below, consistent icon/image tiles.
- C06 Category detail: featured places, regional filters, contextual suggestions.
- C07 Filter sheet: region, date/time, budget, distance, indoor/outdoor, accessibility, interests, weather suitability; reset/apply.
- C08 Map discovery: pins, clustered markers, selected destination preview, list toggle, recenter, manual location.
- C09 Destination detail: image gallery, name, district, overview, activities, opening hours, estimated cost, accessibility, cultural etiquette, map, weather, source/freshness, Save and Add to trip.
- C10 Recommendation explanation: five context rows — weather, time of day, Poya/holiday, seasonality, group emotion (only with consent); show favorable/neutral/unfavorable/unknown with text and icon; explain why this place fits, allow feedback. Never invent probability scores.
- C11 Weather context: current conditions, forecast for planned date, update time, uncertainty and indoor alternatives.
- C12 Poya/holiday and event calendar: date selection, event details, opening restrictions only when supported, source link.
- C13 Seasonal guide: region-specific travel windows and limitations; no island-wide oversimplification.
- C14 Saved destinations: collections, remove/undo, empty state, add to itinerary.
- C15 Recommendation feedback: relevant/not relevant, optional reason, thank-you.
- C16 Compare destinations: two or three options, travel time, cost, contextual suitability, choose destination.

- C17 Explore places landing: search by place, region or experience; Popular places, Near your selected location, Hidden gems (only if supported by data), Recommended for you, and Browse by province/district; display reason and data freshness.
- C18 Regional exploration: Sri Lanka region/province directory, map and destination collections; district drilldown, region overview and nearby places. Keep a list alternative to the map.
- C19 Things to do: discover activities by nature, culture, wildlife, beaches, food and adventure; activity duration, indicative cost, associated destination and contextual suitability.
- C20 Destination nearby experiences: nearby attractions and activities, map/list, distance and estimated travel time, save or add to trip; no fabricated availability.
- C21 Curated destination collection: editorial or AI-suggested theme, description, place cards, map and Save collection; identify collection type.
- C22 Place selection for planning: multi-select places, selected count, remove/reorder, choose new or existing trip; validate date, travel and budget constraints before applying.

Tourism category taxonomy: Nature & Landscapes; Beaches & Coastal; Wildlife & Safari; Culture & Heritage; History & Archaeology; Religious & Spiritual; Adventure & Outdoor; Water & Marine; Wellness & Ayurveda; Tea/Agriculture; Food & Culinary; Shopping & Markets; Entertainment & Nightlife; Festivals & Events; Family & Recreation; Urban & City; Photography & Scenic; Educational & Learning.

### J. Explore ready-made trips and pre-planned itineraries (connected to all four components)
Treat ready-made trips as reusable example itineraries or curated templates, not confirmed tours or bookings. Users can browse them without generating an itinerary from scratch. Distinguish editorial templates, AI-suggested templates and the user's private saved plans. Never expose another user's trip or group conversation without explicit sharing permission. Use only supported catalogue data or clearly labeled demo examples.
- J01 Ready-made trips landing: Places / Ready-made trips / Shared plans segmented control, featured plans, recommended plans, browse by duration, region, budget and travel style; prominent Create with AI action. Cards include cover image, trip title, days, places count, starting region, indicative budget and Save.
- J02 Trip collection directory: Weekend escapes, 1-day trips, 2–3-day escapes, 4–7-day tours, longer island journeys, beach, heritage, wildlife, hill country, family and adventure collections.
- J03 Trip collection detail: introductory photo, description, matching itinerary cards, filter and sort, back to collection directory.
- J04 Itinerary search: natural-language queries such as “3-day cultural trip under LKR 50,000”, recent searches, structured suggestions and clear history.
- J05 Itinerary search results: result count, active filter chips, cards and list/map view where suitable; empty, loading and retry states.
- J06 Trip filters: duration, starting point, destination regions, date/season, budget total or per person, travel style, group type, pace, transport preference and accessibility; reset/apply. Do not promise feasibility before validation.
- J07 Ready-made trip details: photo gallery, title, overview, duration, route map, stops, highlights, day-by-day expandable schedule, indicative budget breakdown, transport options, seasonal notes and source/freshness; sticky Use this plan and Save actions.
- J08 Template day detail: activity timeline, travel legs, meal/rest suggestions, opening-hour caveats, estimated costs, map and place detail links.
- J09 Template route preview: map with numbered stops, total travel time/distance estimates, per-leg transport choices, alternative routes and validation status.
- J10 Template contextual suitability: check selected travel dates against weather, time of day, Poya/holidays and seasonality; group emotion only when consented signals exist; distinguish unknown information from favorable conditions.
- J11 Compare ready-made trips: compare up to three plans by duration, stops, estimated cost, travel time, pace, region and contextual suitability; select a plan.
- J12 Customize this plan: editable dates, origin, group size, interests, budget, pace and transport; allow keeping must-visit places and removing optional stops. Send the template and preferences into a new or existing planning chat; allow manual adjustments as inputs, then validate through the same agent workflow.
- J13 Customize preferences and stops: select, reorder, add from Explore Places, replace or remove activities; preserve locked stops and show conflict warnings.
- J14 Validate and adapt template: show progress for contextual checks, route optimization, budget checks and group preferences where applicable; allow cancel/retry; no fake percentages.
- J15 Adapted itinerary review: original vs personalized plan, changed and retained stops, reason for each change, cost/time estimates and unresolved constraints; accept or return to edit.
- J16 Save as my trip: name, dates, private/group sharing choice, save confirmation; create an independent editable copy without modifying the original template.
- J17 Saved trip templates: bookmarked ready-made plans, collection filters, remove/undo, compare, open and customize; separate from My Trips.
- J18 Template unavailable or outdated: explain missing or stale data, preserve saved reference, suggest alternatives or refresh if available; do not silently remove a user's plan.

### D. AI assistant and itinerary creation (Components 1–4)
- D01 AI assistant landing: welcoming prompt, example requests, start new chat, recent chats.
- D02 Conversation: user/assistant bubbles, streaming indicator, editable input, language selector, optional microphone only if supported, contextual destination cards, source links.
- D03 Clarification: inline date, budget, group size and interest selectors; allow natural language answer in the existing chat; do not require a separate planning wizard.
- D04 Planning progress: meaningful steps such as finding places, comparing routes, checking context and assembling itinerary; cancel/retry; no fake percentage or chain-of-thought.
- D05 Generated trip overview: title, dates, travelers, budget estimate, route summary, day tabs, contextual highlights, Save trip after destination approval, route optimization and nightly accommodation review.
- D06 Day-by-day itinerary: chronological timeline with arrival/departure, activity duration, travel legs, breaks, estimated costs and weather.
- D07 Activity detail sheet: edit time, duration, replace, remove, lock activity.
- D08 Edit itinerary: reorder with accessible move controls, add stop, detect scheduling conflicts, save changes.
- D09 Alternative itinerary comparison: current versus proposed, cost/time differences, retained preferences, choose.
- D10 Trip settings: dates, origin, travelers, budget, pace, constraints; preview impact before regenerating.
- D11 Chat history: search, rename, delete confirmation, resume conversation.
- D12 Share/export trip: preview, share link or printable itinerary if supported, privacy options.

### E. Transportation and budget (Component 2)
- E01 Route overview: origin/destination/waypoints, map, total distance/time, route alternatives.
- E02 Transport mode selection: train, bus, car, tuk-tuk, walking as available; duration, cost range, transfers, source freshness.
- E03 Route comparison: fastest, lowest cost, balanced; explain tradeoffs, no fabricated real-time prices.
- E04 Public transport details: station/stop, departure/arrival, transfers, schedule source, last checked, unavailable schedule fallback.
- E05 Private transport guidance: estimated rental/ride costs, capacity, provider link if verified; no fake booking confirmation.
- E06 Route leg details: start/end, walking segments, instructions, map and accessibility information when known.
- E07 Budget dashboard: total budget, estimated allocation, remaining estimate, categories transport/accommodation/food/activities/other, per-person toggle.
- E08 Budget editor: limits per category, currency, traveler count, strict/flexible budget, validation.
- E09 Optimization results: original versus optimized estimate, time/cost tradeoff, suggested substitutions, apply or keep current.
- E10 Accommodation guidance: area, estimated price range, proximity, preferences, external source; no booking engine.
- E11 Transport disruption: delayed/unavailable route, source timestamp, alternatives, trigger replan.

### F. Group travel and emotional intelligence (Component 3)
- F01 Group trips hub: active groups, pending invites, create/join.
- F02 Create group: name, trip dates, invite method, owner permissions.
- F03 Join/invite: code or link, pending/expired/invalid states.
- F04 Group overview: members, itinerary, decisions, shared budget, conversation entry.
- F05 Group members: roles, invite, leave, remove confirmation for authorized owner.
- F06 Group conversation: messages, sender labels, timestamps, reply, AI suggestion card; show consent status and opt-out controls.
- F07 Personal preferences: each member sets interests, budget, pace and constraints; privacy visibility controls.
- F08 Group preference summary: aggregated common interests and differing priorities; no exposure of private preferences without permission.
- F09 Group mood insight: tentative aggregate signals, confidence/unknown if available, plain-language caveat, correct interpretation, disable analysis. Never diagnose or label individuals as problematic.
- F10 Decision support: competing proposals, common ground, constraints and compromise suggestions.
- F11 Poll creation: options, deadline optional, voting rules, preview.
- F12 Voting: option cards, vote/change vote if permitted, participation status.
- F13 Consensus results: vote distribution, unresolved concerns, decision rationale, accept or reopen; never equate AI inference with consent.
- F14 Group itinerary review: changes, affected members, approval status, apply according to group permissions.
- F15 Group settings: privacy, emotion-analysis controls, notifications, leave/delete group confirmation.

### G. Active travel and dynamic replanning (Component 4)
- G01 Active trip dashboard: current day, next activity, progress, map, upcoming weather and alerts.
- G02 Today timeline: completed/current/upcoming/skipped stops, check-in or manual completion, edit.
- G03 Disruption notification: weather, closure, transport delay or changed preference; severity, source, time, affected stop.
- G04 Disruption detail: what changed, affected itinerary, available actions, uncertainty.
- G05 Replan preferences: keep must-visit places, budget, end time, pace, group preferences; choose what may change.
- G06 Replanning progress: check alternatives, route feasibility, budget and preferences; cancel.
- G07 Replan comparison: before/after timeline, changed/retained stops, time and cost delta, explanation.
- G08 Alternative activity detail: suitability, availability caveat, route impact.
- G09 Accept/reject replan: explicit confirmation, group approval when required, retain previous plan if rejected.
- G10 Updated itinerary: change summary, new route, undo/version history where supported.
- G11 Offline trip: cached itinerary, last synced, unavailable live checks, retry; never show stale data as current.
- G12 Trip completion: summary, optional feedback, save to history.

### H. Trips, profile and settings
- H01 My trips: upcoming, active, completed, drafts; search and create.
- H02 Trip detail: overview, itinerary, map, budget, group, edit and share.
- H03 Trip history: completed trips, duplicate plan, archive/delete confirmation.
- H04 Notifications inbox: all/unread, weather/route/group/system categories, mark read, deep links.
- H05 Profile: avatar, name, email, preferences, saved places, trips, settings, help, logout.
- H06 Edit profile: name, avatar, email change verification if supported, save/cancel.
- H07 Travel preferences: interests, budget, pace, transport, accessibility, reset personalization.
- H08 Language settings: English/Sinhala, mixed-language input handling, preview.
- H09 Notification settings: disruption, trip reminders, group updates, optional promotional notifications off by default.
- H10 Privacy and consent: location, conversation analysis, research participation, data retention explanation, withdrawal.
- H11 Security: change password, active sessions if supported, sign out other sessions.
- H12 Data controls: request export/delete account, consequences, reauthentication and confirmation.
- H13 Help center: searchable FAQs, contact/support form, report incorrect destination data.
- H14 About: research prototype disclosure, version, terms, privacy, acknowledgements and data sources.
- H15 Logout confirmation: cancel/sign out, warn about unsynced drafts, return to login.

- H16 Resume planning: list unfinished personal trip drafts with last edited time, completed planning steps, next action, Resume or Discard confirmation; restore the previous state.
- H17 Upcoming planned trips: date-grouped trip cards with days until departure, itinerary preview, group members, contextual alerts and readiness status; edit or start trip.
- H18 Existing plan explorer: open any authorized personal/shared plan, switch between Overview, Itinerary, Places, Route, Budget and Group tabs; browse all planned stops and open destination details without losing trip state.
- H19 Planned places checklist: all places in the selected itinerary grouped by day, visited/upcoming/skipped indicators, map/list toggle, add or replace stops and review resulting changes.
- H20 Duplicate or reuse previous trip: choose a completed or upcoming plan, copy selected stops and preferences, set new dates and group size, revalidate all time-sensitive information before saving a new draft.

### I. Proposed admin and research console (desktop)
Separate authenticated interface; no public access to research records. Sidebar: Overview, Destinations, Data Sources, Context, Recommendations, Transport, Group Research, Replanning, Evaluation, Users, Feedback, Settings, Audit.
- I01 Admin login: secure role-based entry, no public registration.
- I02 Overview: dataset freshness, service health, pending reviews, recent incidents, navigation to details. Use illustrative values labeled Demo.
- I03 Destination management: searchable paginated table, categories, district, source, review status, last updated.
- I04 Destination editor: structured fields, coordinates, images/license, opening hours, cost, tags, accessibility, provenance, preview, validation.
- I05 Data source registry: SLTDA, places, weather, calendars, transport and other configured sources; permission/provenance, last sync, status.
- I06 Ingestion monitoring: job history, failed records, retry, validation errors, freshness and duplicate checks.
- I07 Knowledge base health: structured records, vector indexing coverage, missing fields, sync consistency; no invented operational metrics.
- I08 Context configuration: five dimensions, versioned weights/configuration, validation, preview, audit history; only expose editable settings if supported.
- I09 Recommendation test workspace: sample query, candidate results, context adjustments, final ranking, baseline comparison, anonymized test cases.
- I10 Transport test workspace: route inputs, constraints, alternatives, estimated cost/time, feasibility and source quality.
- I11 Group research dashboard: consented/anonymized aggregate emotion, intent and consensus evaluation; suppress small groups, no raw private chats by default.
- I12 Multilingual evaluation: language detection, translation/normalization examples, preference extraction errors, anonymized samples.
- I13 Replanning evaluation: disruption scenario, original/new itinerary, retained constraints, feasibility, cost/time changes.
- I14 Agent orchestration monitoring: request ID, agent stages, latency, success/failure, sanitized errors, retry where safe; no hidden reasoning traces.
- I15 Research evaluation: model/version, dataset split, sample size, baseline, experiment filters, recommendation relevance/ranking metrics, route efficiency, emotion/intent classification metrics, replanning constraint retention and latency. Only display metrics actually collected; placeholders labeled Demo or Not measured.
- I16 User management: minimal user data, role/status, search, suspend/reactivate confirmation, no password visibility.
- I17 Consent administration: consent version, aggregate participation, withdrawal processing, restricted access.
- I18 Feedback and issue queue: category, status, priority, assignment, resolution notes.
- I19 Audit logs: actor, action, entity, timestamp, filter, detail; immutable presentation.
- I20 Admin settings/profile: roles, preferences, security, logout confirmation.

- I21 Ready-made itinerary catalogue: proposed admin-only table with title, duration, regions, provenance, draft/published/archived status and last reviewed; searchable and filterable.
- I22 Template editor and preview: proposed admin-only interface to organize days/stops, indicative costs, transport notes, source references and images; validate and preview before publishing; archive rather than silently deleting references. Include only if catalogue management is implemented.

### K. Chat-first orchestration and selection — essential new frames
- K01 Chats inbox: personal and group chats, unread counts, planning stage, latest message, active monitoring indicator, create solo/group chat, search.
- K02 New trip chat: choose solo/group, name, invite; open conversation immediately without requiring full trip form.
- K03 Group chat entry: welcome message, member join events, human conversation, explicit @WANDARAYA trigger and Plan trip action.
- K04 Mixed-language conversation: English, Sinhala and Singlish original messages, per-viewer translation, tap original, uncertain translation and correction.
- K05 Agent trigger and acknowledgement: assistant summarizes request, visible trigger source, no repeated unsolicited interruptions.
- K06 Missing-information request: inline missing-field chips, one focused question at a time, examples of typed and quick responses.
- K07 Conflicting information: two different dates or budgets, ask group to resolve; explicit hard/soft constraints and optional skip.
- K08 Pinned editable trip brief: complete fields, unknown fields, confirmed facts, correction and group confirmation.
- K09 Group vibe processing state: discreet consent-aware aggregate insight, explicit preferences, opt-out and correction; no individual labels.
- K10 Joint recommendation progress: checking interests/context and finding places; partial failure/retry without losing chat.
- K11 Inline destination recommendation batch: photo cards, five context reasons, estimated cost/time, Select/Skip/Details; alternatives.
- K12 Destination shortlist: shared selections, suggested-by attribution, selected count, add from Explore, remove, propose replacements.
- K13 Group disagreement and vote: two alternatives, compromise, vote results and unresolved concerns, explicit decision rule.
- K14 Finalize selected places: confirm exact set, must-visit locks, approval state, trigger route only after confirmation.
- K15 Route optimization progress: selected places pinned, constraints, meaningful stages and cancel/retry.
- K16 Inline optimized route options: map thumbnail, day sequence, time/distance/cost, fastest/cheapest/balanced where feasible, open full map, select.
- K17 No feasible route: conflict explanation and choices to modify duration, budget or selected stops; approval before changes.
- K18 Confirm route and transport: selected route legs, group approval, estimated cost, proceed to nightly stays.
- K19 Overnight stay detection: night count, dates, areas based on route; day-trip no-stay branch.
- K20 Night-by-night hotel suggestions: Night 1 of 4, option cards, price range, room suitability, distance, source, Select/Compare/Own stay.
- K21 Accommodation comparison: compare options for same night, map, indicative total, check-in/out, availability unknown unless verified.
- K22 Hotel detail: image, area, amenities only if supported, room/guest capacity, indicative rates, source link, select not book.
- K23 Stay selection summary: every night covered, multi-night reuse, own stay, explicitly skipped nights, remaining decisions, confirm.
- K24 Lodging route/budget revalidation: changed travel time, costs and conflicts; confirm revised route if material.
- K25 Complete itinerary card in chat: days, approved places, route, lodging, budget, version, review/change/finalize.
- K26 Final approval: unresolved decisions, participant approvals, permissions, confirm and save to Trips.
- K27 Confirmed trip pinned in chat: view itinerary, start trip, share, monitor status and version.
- K28 Chat monitoring card: last checked, sources, next check if known, active/paused/stale status, settings.
- K29 Proactive disruption message: rain/closure/delay example, affected stop, source, severity and request for missing details.
- K30 Replan clarification: multilingual replies, changed group intent, retain locked/completed stops and budget.
- K31 Replan recommendation and replacement selection: alternative cards, selection/voting and confirmation before route rerun.
- K32 Reoptimized remaining route and lodging impacts: revised legs, overnight changes, cost/time delta, preserve unaffected days.
- K33 Inline before/after replan approval: accept/reject, group decision state, previous itinerary retained until approval.
- K34 Updated plan and history: new version pinned, change summary, old cards superseded, monitoring resumes.
- K35 Chat failure/offline: human message pending, stale plan, partial agent failure, retry or manual choice, no data loss.
- K36 Concurrent updates and superseded recommendation: new group message changes constraints, refresh brief, review impacted stages, old actions disabled.
- K37 Chat permissions and privacy: roles, translation settings, individual analysis consent, mute, leave, report.

### L. Shared trips and publishing — proposed supporting UX
- L01 Shared plans discovery: Explore third tab, searchable authorized published plans, duration/region/budget filters.
- L02 Shared itinerary detail: sanitized public view, author if consented, day timeline, map, dates/freshness, Save/Use this plan/Share/Report.
- L03 Use shared plan: select new/existing chat, import stops as proposals, ask missing details, revalidate and confirm through K workflow.
- L04 Publish trip: from finalized plan, choose visibility, show exactly what is shared, required group authorization, no private chat or emotion data.
- L05 Share link preview: sanitized snapshot, link access rules, copy/share, revoke or expire link if supported.
- L06 My published plans: manage visibility, edit public summary, unpublish, show sharing status and owner controls.
- L07 Saved shared plans: bookmarked plans distinct from personal drafts and curated templates, removed/unavailable state.
- L08 Report shared plan: reason, optional details, confirmation; no public exposure of reporter.
- L09 Unauthorized/revoked link: neutral message, request access or Explore; no disclosure of private content.

## 6. Reusable component library
Create variants for primary/secondary/outline/destructive buttons; text fields, password, search, date range, numeric budget, select, chips, toggles, radio, checkbox; destination card (horizontal/vertical/compact), ready-made trip card, itinerary collection tile, saved-template bookmark, place/plan segmented control, day-count and budget chips, resume-draft card, trip status badge, planned-place checklist row, context insight row, weather card, event card, route card, transport leg, budget breakdown, itinerary timeline, map marker and cluster, chat bubble, assistant response, group member/avatar, poll, consensus summary, disruption banner, notification row, source/freshness label, progress stepper, modal, bottom sheet, snackbar, tabs, navigation, skeleton, empty/error state, pagination, admin data table and chart legends. Define default, hover (web), pressed, focused, selected, disabled, loading and error states. Use semantic status icons and labels, not color alone.

## 7. Screen-level layout rules
Home: compact header, search, one strong hero CTA, continue-trip card, horizontal category rail, recommendation cards, contextual event section. Explore: sticky Places / Ready-made trips / Shared plans tabs, mode-specific search/filter rows, scrollable destination or itinerary cards and map/list where useful. Ready-made trip detail: image-led overview, clear duration/budget/route facts, day accordion, sticky Use this plan action. My Trips: status tabs and resume cards; existing plan explorer uses itinerary/map/budget tabs. Destination detail: large photo, overlay back/save, readable information hierarchy, sticky bottom Add to trip. Chat: compact header, scrollable messages, fixed keyboard-aware composer, persistent planning status strip and actionable inline AI cards. Human messages remain the primary conversation; auxiliary sheets return to the same chat. Itinerary: summary, day selector, vertical timeline, sticky primary action. Route: map upper half with expandable bottom sheet; desktop split map/list. Group: chat opens by default; header links to pinned plan, decisions and members. All planning actions return to the originating chat. Replan: warning header, affected activity, before/after comparison and explicit accept/reject. Profile: identity header and grouped settings rows. Admin: 240px sidebar, top breadcrumb, content grid, accessible tables, restrained charts and clear filters. Do not use consumer photo-heavy layouts in admin.

## 8. Connected prototype flows
**Primary end-to-end prototype (mandatory, supersedes any shortcut below):** Login → Home → Chats → create group → invite/join → human multilingual conversation → @WANDARAYA → missing questions → confirmed brief → Component 1 + 3 place recommendations → shortlist/vote → finalize places → Component 2 route optimization → choose route/transport → select every night's accommodation → revalidate route/budget → final itinerary approval → saved trip → active trip monitoring → disruption in same chat → multilingual clarification → replacement selection if needed → reroute/recheck stays → accept/reject → updated pinned plan. Link K01–K37 in coherent order. Show solo and no-overnight branches. All legacy detail screens below are contextual drill-downs, not alternate mandatory planning funnels.
**Community flow:** Explore Shared plans → preview → Use this plan → chat brief and revalidation → same decision gates → finalize → publish sanitized itinerary with permission → share link → recipient previews and copies into own chat.

1. Splash → Welcome → Register/Login → Language → Onboarding → Home.
2. Home → Explore → Filters → Destination → Why recommended → Add to trip → Itinerary.
3. Chats → Clarify → Recommendations → Confirm places → Route comparison → Confirm route → Nightly stays → Budget revalidation → Final review → Save.
4. Trips → Create group → Invite → Group chat → Preference summary → Poll → Consensus → Shared itinerary.
5. Active trip → Disruption alert → Replan constraints → Alternatives → Compare → Accept → Updated trip; rejection returns unchanged plan.
6. Profile → Preferences/language/privacy/security → Save → Profile → Logout → Login.
7. Admin login → Data source failure → Ingestion details → Review/retry → Audit; evaluation dashboard → experiment detail.
8. Permission denied → manual location; offline → cached itinerary; failed generation → retry without losing inputs; expired invite → request new link.

9. Explore → Places → Region/category → Place details → Select places → New or existing trip → Validate → Save.
10. Explore → Ready-made trips → Collection/search → Filter → Template details → Customize → Validate → Compare original/personalized plan → Save as my trip → My Trips.
11. Explore → Ready-made trips → Bookmark → Saved trip templates → Open → Use this plan.
12. Home → Continue planning → Draft → Resume previous step → Save → Upcoming trips → Existing plan explorer → Start trip.
13. My Trips → Completed trip → Duplicate → New dates/preferences → Revalidate → Save new draft; original remains unchanged.

## 9. Realistic illustrative content
Use one coherent example throughout: “Hill Country & Southern Coast”, 5 days, 3 travelers, LKR 120,000 illustrative total budget, starting Colombo. Example destinations: Kandy, Ella, Galle, Weligama. Example preference: scenic nature, local food, relaxed pace. Example disruption: rain may affect an outdoor activity; offer an indoor alternative and show what remains unchanged. Example group conflict: one traveler prefers hiking, another prefers a relaxed day; suggest a compromise and request a vote. Illustrative ready-made trip cards: “Southern Coast Weekend” (2 days), “Cultural Triangle Discovery” (3 days), “Hill Country Escape” (4 days), “Hill Country & Southern Coast” (5 days), and “Sri Lanka Highlights” (7 days). These are proposed template titles, not verified travel products. Include a saved-template example, an unfinished personal draft and an upcoming personalized trip; keep their statuses and data consistent across screens. All prices, weather, schedules, scores and research metrics are mock data, not verified facts. Do not present a route as feasible without validation. Use LKR formatting and local date/time conventions; show timezone where needed.

## 10. Accessibility, trust and edge cases
WCAG AA contrast target, minimum 48px touch targets, text scaling, screen-reader labels, visible focus, logical reading order, reduced motion, accessible chart/table alternatives, Sinhala text wrapping and keyboard support. Include no-results, no saved places, no trips, no group messages, offline, slow network, permission denied, invalid form, expired session, API failure, partial agent failure, unknown context, stale source, conflicting constraints, budget exceeded, no feasible route, no consensus, declined consent and successful save states. Preserve user input on recoverable errors. Never require emotion analysis for core functionality. Show source and freshness when available, uncertainty when data is missing, and distinguish estimates from confirmed facts. Ask before applying itinerary changes. No fabricated ratings, reviews, availability or safety guarantees.

## 11. Generation sequence and quality gate
Generate batches in this order: design system + A/B; K01–K14; K15–K27; K28–K37; C/J/L; D/E/F/G contextual detail frames; H; I; then tablet/web adaptations and edge states. Prioritize the connected chat prototype over isolated screens. If Stitch limits output, generate one batch at a time using this master brief and reference the previously generated frames; do not redesign the brand between batches. Name frames with the exact IDs above. Provide a component sheet, screen index and linked prototype where supported. For each screen verify clear purpose, primary action, navigation/back behavior, realistic content, consistent tokens, accessibility and applicable loading/empty/error states. Ensure all four research capabilities are visibly demonstrated in the connected journey. Do not omit authentication, consent, settings, logout or failure states. Verify all three Explore tabs, ready-made itinerary discovery and customization, saved templates, resume planning, existing plan exploration and trip duplication. Generate every numbered frame, retaining all 153 original IDs plus 37 K and 9 L frames (199 total). Where legacy frames overlap with chat cards, render them as detail sheets or state variants of the same workspace; never introduce a competing planning architecture. Include proposed admin catalogue screens. Use the updated chat-first rules above as the source of truth. Deliver polished UI frames rather than a written explanation of the design.


## 12. Concrete conversation and decision example (mock data only)
Use one 5-day, 4-night group trip with three travelers and a LKR 120,000 total illustrative budget. Example dialogue: A: “Let's go to Ella and the south coast.” B: “අපිට ටිකක් relax වෙන්න ඕන.” C: “I prefer scenic train rides but no long hikes.” A: “@WANDARAYA plan our trip.” Assistant: “I have the group size and preferences. What dates are you traveling, and where will you start?” A: “From Colombo, 10–14 January.” Assistant asks remaining essential budget/transport details only. Once confirmed, it suggests Kandy, Ella, Galle and Weligama with contextual reasons; group selects or declines individual stops and confirms. Then the route is optimized; show illustrative alternatives without promising feasibility. Night 1 Kandy, Nights 2–3 Ella, Night 4 southern coast are merely example lodging areas, subject to route validation. Show selectable mock property options with clearly marked estimates; include one own-stay example and a multi-night reuse option. Present the final 5-day plan and estimated budget only after accommodation choices and validation. On day 3 a hypothetical weather alert affects an outdoor stop: assistant posts in chat, asks whether to keep the must-visit stop, offers a replacement, checks remaining route and hotel impact, and waits for group confirmation. Use clear Demo labels for weather, hotels, schedules, prices and route estimates. Never depict a reservation as made.

## 13. Final acceptance checklist
Every core stage is reachable within the same chat; human group conversation remains available during processing; original and translated messages are distinguishable; missing details are collected before recommendations; Component 1 + 3 work together with five-context explanations; destination set explicitly confirmed before final route optimization; each required night addressed before final itinerary; lodging changes trigger revalidation; monitoring posts to same chat and replanning requires approval; shared plans are sanitized and copied independently; Explore, account, profile, settings and logout remain complete; optional admin features remain separate. Preserve exact brand tokens and logo, use accessible contrast, and generate individual high-fidelity frames, not a collage.
