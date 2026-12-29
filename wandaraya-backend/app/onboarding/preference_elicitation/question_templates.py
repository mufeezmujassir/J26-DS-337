"""Question templates (en/si/mixed) for PPE.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .models import Question

KIND_TO_TEMPLATE_SUFFIX = {
    "missing": "ask",
    "low_confidence": "ask",
    "needs_confirmation": "confirm",
    "conflict": "conflict",
}

# Canonical field labels for quoting (no raw chat snippets).
FIELD_LABELS: Dict[str, str] = {
    "trip_type": "trip type",
    "vibe": "vibe",
    "duration_days": "trip duration (days)",
    "budget_per_person_per_day": "budget per person per day",
    "group_size": "group size",
    "has_children": "children in the group",
    "has_elderly": "elderly members in the group",
    "avoid_tags": "things to avoid",
    "must_include_areas": "must-include areas",
    "exclude_areas": "areas to exclude",
    "departure_point": "departure point",
    "start_date": "start date",
    "end_date": "end date",
    "budget_currency": "budget currency",
    "budget_tier": "budget tier",
    "interest_vector": "interests",
    "member_top_interests": "member interests",
    "vibe_phrases": "vibe phrases",
    "consistency_solo_group_size": "solo trip and group size consistency",
    "consistency_group_size_trip_type": "group size and trip type consistency",
    "consistency_children_group_size": "children and group size consistency",
}

# Marker for draft si/mixed wording: needs native review.
NATIVE_REVIEW_NOTE = "needs native review"

# Templates: template_id -> {en, si, mixed}
# Sinhala/mixed are drafts and need native review.
TEMPLATES: Dict[str, Dict[str, str]] = {
    "trip_type.ask": {
        "en": "What kind of trip is this (for example family, friends, honeymoon, solo, cultural, or pilgrimage)?",
        "si": "මෙය කුමන ආකාරයේ සංචාරයක්ද (උදා: පවුල, මිතුරන්, හනිමූන්, තනි, සංස්කෘතික, වන්දනා)?",  # si draft, needs native review
        "mixed": "Me trip eka mokakda type eka (family, friends, honeymoon, solo, cultural, pilgrimage)?",  # mixed draft, needs native review
    },
    "trip_type.confirm": {
        "en": "Just to confirm, is the trip type \"{value}\"? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, සංචාර වර්ගය \"{value}\" ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, trip type eka \"{value}\" da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "trip_type.conflict": {
        "en": "I heard different trip types. Should we go with \"{value}\"? Please answer yes or no.",
        "si": "විවිධ සංචාර වර්ග ඇසුණා. \"{value}\" ලෙස යමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Trip type eka gana podi mismatch ekak thiyenawa. \"{value}\" ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "vibe.ask": {
        "en": "What vibe do you want (relaxed, active, adventurous, mixed, or cultural)?",
        "si": "ඔබට අවශ්‍ය vibe එක කුමක්ද (relaxed, active, adventurous, mixed, cultural)?",  # si draft, needs native review
        "mixed": "Oyalata ona vibe eka mokakda (relaxed, active, adventurous, mixed, cultural)?",  # mixed draft, needs native review
    },
    "vibe.confirm": {
        "en": "Just to confirm, is the vibe \"{value}\"? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, vibe එක \"{value}\" ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, vibe eka \"{value}\" da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "vibe.conflict": {
        "en": "I heard different vibes. Should we go with \"{value}\"? Please answer yes or no.",
        "si": "විවිධ vibe එකක් ඇසුණා. \"{value}\" ලෙස යමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Vibe eka gana podi mismatch ekak thiyenawa. \"{value}\" ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "duration_days.ask": {
        "en": "How many days is the trip?",
        "si": "සංචාරය දින කීයක්ද?",  # si draft, needs native review
        "mixed": "Trip eka days kiyakda?",  # mixed draft, needs native review
    },
    "duration_days.confirm": {
        "en": "Just to confirm, is the trip duration {value} day(s)? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, සංචාරය දින {value}ක්ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, trip eka days {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "duration_days.conflict": {
        "en": "I heard different trip lengths. Should we use {value} day(s)? Please answer yes or no.",
        "si": "සංචාර දිග වෙනස් ලෙස ඇසුණා. දින {value}ක් භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Trip duration eka gana mismatch ekak thiyenawa. Days {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "budget_per_person_per_day.ask": {
        "en": "What is your budget per person per day (please include currency)?",
        "si": "එක් පුද්ගලයෙකුට දිනකට budget එක කොපමණද (currency එකත් කියන්න)?",  # si draft, needs native review
        "mixed": "Per person per day budget eka kiyada (currency ekath danna)?",  # mixed draft, needs native review
    },
    "budget_per_person_per_day.confirm": {
        "en": "Just to confirm, is the budget {value} per person per day? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, budget එක එක් පුද්ගලයෙකුට දිනකට {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, per person per day budget eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "budget_per_person_per_day.conflict": {
        "en": "I heard different budgets. Should we use {value} per person per day? Please answer yes or no.",
        "si": "budget එක ගැන වෙනස් අගයන් ඇසුණා. එක් පුද්ගලයෙකුට දිනකට {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Budget eka gana mismatch ekak thiyenawa. Per person per day {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "group_size.ask": {
        "en": "How many people are travelling?",
        "si": "සංචාරය කරන පුද්ගලයින් කී දෙනෙක්ද?",  # si draft, needs native review
        "mixed": "Travel karana kena kiyakda?",  # mixed draft, needs native review
    },
    "group_size.confirm": {
        "en": "Just to confirm, is the group size {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, කණ්ඩායමේ ප්‍රමාණය {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, group size eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "group_size.conflict": {
        "en": "I heard different group sizes. Should we use {value} people? Please answer yes or no.",
        "si": "කණ්ඩායම් ප්‍රමාණය වෙනස් ලෙස ඇසුණා. {value} දෙනෙක් ලෙස යමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Group size eka gana mismatch ekak thiyenawa. {value} kena ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "has_children.ask": {
        "en": "Are any children travelling with you? Please answer yes or no.",
        "si": "ළමයින් යනවාද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Lamai inndada trip eke? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "has_children.confirm": {
        "en": "Just to confirm, are children travelling ({value})? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, ළමයින් යනවාද ({value})? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, lamai inndada ({value})? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "has_children.conflict": {
        "en": "I heard different answers about children. Should we treat it as {value}? Please answer yes or no.",
        "si": "ළමයින් ගැන වෙනස් පිළිතුරු ඇසුණා. {value} ලෙස සැලකිය යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Lamai gana mismatch ekak thiyenawa. {value} widihata gannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "has_elderly.ask": {
        "en": "Are any elderly people travelling with you? Please answer yes or no.",
        "si": "වැඩිහිටි පුද්ගලයින් යනවාද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Elderly kenek inndada trip eke? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "has_elderly.confirm": {
        "en": "Just to confirm, are elderly people travelling ({value})? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, වැඩිහිටි පුද්ගලයින් යනවාද ({value})? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, elderly kenek inndada ({value})? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "has_elderly.conflict": {
        "en": "I heard different answers about elderly travellers. Should we treat it as {value}? Please answer yes or no.",
        "si": "වැඩිහිටි සංචාරකයන් ගැන වෙනස් පිළිතුරු ඇසුණා. {value} ලෙස සැලකිය යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Elderly travellers gana mismatch ekak thiyenawa. {value} widihata gannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "avoid_tags.ask": {
        "en": "Is there anything you want to avoid (for example nightlife, hiking, crowds)?",
        "si": "ඔබට අත්හැරීමට අවශ්‍ය දේවල් තියෙනවද (උදා: nightlife, hiking, crowds)?",  # si draft, needs native review
        "mixed": "Avoid karanna ona deyak thiyenawada (example: nightlife, hiking, crowds)?",  # mixed draft, needs native review
    },
    "avoid_tags.confirm": {
        "en": "Just to confirm, should we avoid {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, අපි {value} අත්හැරිය යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, {value} avoid karannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "avoid_tags.conflict": {
        "en": "I heard different preferences about avoiding things. Should we avoid {value}? Please answer yes or no.",
        "si": "අත්හැරීම ගැන වෙනස් අදහස් ඇසුණා. අපි {value} අත්හැරිය යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Avoid karana dewal gana mismatch ekak thiyenawa. {value} avoid karannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "must_include_areas.ask": {
        "en": "Are there any places you must include in the trip?",
        "si": "සංචාරයට අනිවාර්යයෙන් ඇතුළත් කළ යුතු ස්ථාන තියෙනවද?",  # si draft, needs native review
        "mixed": "Trip eke must include karanna ona places thiyenawada?",  # mixed draft, needs native review
    },
    "must_include_areas.confirm": {
        "en": "Just to confirm, should we include {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, අපි {value} ඇතුළත් කළ යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, {value} include karannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "must_include_areas.conflict": {
        "en": "I heard different place preferences. Should we include {value}? Please answer yes or no.",
        "si": "ස්ථාන ගැන වෙනස් අදහස් ඇසුණා. අපි {value} ඇතුළත් කළ යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Places gana mismatch ekak thiyenawa. {value} include karannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "exclude_areas.ask": {
        "en": "Are there any places you want to exclude from the trip?",
        "si": "සංචාරයෙන් අත්හැරීමට අවශ්‍ය ස්ථාන තියෙනවද?",  # si draft, needs native review
        "mixed": "Trip eken exclude karanna ona places thiyenawada?",  # mixed draft, needs native review
    },
    "exclude_areas.confirm": {
        "en": "Just to confirm, should we exclude {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, අපි {value} අත්හැරිය යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, {value} exclude karannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "exclude_areas.conflict": {
        "en": "I heard different place preferences. Should we exclude {value}? Please answer yes or no.",
        "si": "ස්ථාන ගැන වෙනස් අදහස් ඇසුණා. අපි {value} අත්හැරිය යුතුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Places gana mismatch ekak thiyenawa. {value} exclude karannada? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "departure_point.ask": {
        "en": "Where will you start the trip from (departure point)?",
        "si": "සංචාරය ආරම්භ කරන්නේ කොහෙන්ද (departure point)?",  # si draft, needs native review
        "mixed": "Trip eka start karanne koheda (departure point)?",  # mixed draft, needs native review
    },
    "departure_point.confirm": {
        "en": "Just to confirm, is the departure point {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, departure point එක {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, departure point eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "departure_point.conflict": {
        "en": "I heard different departure points. Should we use {value}? Please answer yes or no.",
        "si": "departure point ගැන වෙනස් අදහස් ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Departure point gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "start_date.ask": {
        "en": "Do you have a start date for the trip? Please share a clear date (YYYY-MM-DD).",
        "si": "සංචාරය ආරම්භ කරන දිනයක් තියෙනවද? පැහැදිලි දිනයක් දෙන්න (YYYY-MM-DD).",  # si draft, needs native review
        "mixed": "Trip eka start karana date ekak thiyenawada? Clear date ekak danna (YYYY-MM-DD).",  # mixed draft, needs native review
    },
    "start_date.confirm": {
        "en": "Just to confirm, is the start date {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, ආරම්භක දිනය {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, start date eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "start_date.conflict": {
        "en": "I heard different start dates. Should we use {value}? Please answer yes or no.",
        "si": "ආරම්භක දිනයන් වෙනස් ලෙස ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Start date gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "end_date.ask": {
        "en": "Do you have an end date for the trip? Please share a clear date (YYYY-MM-DD).",
        "si": "සංචාරය අවසන් කරන දිනයක් තියෙනවද? පැහැදිලි දිනයක් දෙන්න (YYYY-MM-DD).",  # si draft, needs native review
        "mixed": "Trip eka end karana date ekak thiyenawada? Clear date ekak danna (YYYY-MM-DD).",  # mixed draft, needs native review
    },
    "end_date.confirm": {
        "en": "Just to confirm, is the end date {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, අවසන් දිනය {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, end date eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "end_date.conflict": {
        "en": "I heard different end dates. Should we use {value}? Please answer yes or no.",
        "si": "අවසන් දිනයන් වෙනස් ලෙස ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "End date gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "budget_currency.ask": {
        "en": "Which currency is your budget in (for example USD or LKR)?",
        "si": "ඔබේ budget එක කුමන currency එකෙන්ද (උදා: USD හෝ LKR)?",  # si draft, needs native review
        "mixed": "Budget eka mokakda currency eka (USD or LKR)?",  # mixed draft, needs native review
    },
    "budget_currency.confirm": {
        "en": "Just to confirm, is the budget currency {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, budget currency එක {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, budget currency eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "budget_currency.conflict": {
        "en": "I heard different currencies. Should we use {value}? Please answer yes or no.",
        "si": "currency ගැන වෙනස් අදහස් ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Currency gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "budget_tier.ask": {
        "en": "What budget level do you prefer (budget, mid, or luxury)?",
        "si": "ඔබ කැමති budget level එක කුමක්ද (budget, mid, luxury)?",  # si draft, needs native review
        "mixed": "Budget level eka mokakda (budget, mid, luxury)?",  # mixed draft, needs native review
    },
    "budget_tier.confirm": {
        "en": "Just to confirm, is the budget level {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, budget level එක {value} ද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, budget level eka {value} da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "budget_tier.conflict": {
        "en": "I heard different budget levels. Should we use {value}? Please answer yes or no.",
        "si": "budget level ගැන වෙනස් අදහස් ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Budget level gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "interest_vector.ask": {
        "en": "What interests matter most to you (for example beach, culture, wildlife)?",
        "si": "ඔබට වැදගත් interests මොනවාද (උදා: beach, culture, wildlife)?",  # si draft, needs native review
        "mixed": "Oyageta important interests mokakda (beach, culture, wildlife)?",  # mixed draft, needs native review
    },
    "interest_vector.confirm": {
        "en": "Just to confirm, are these interests right: {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, මේ interests හරිද: {value}? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, me interests hari da: {value}? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "interest_vector.conflict": {
        "en": "I heard different interests. Should we use {value}? Please answer yes or no.",
        "si": "interests ගැන වෙනස් අදහස් ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Interests gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "member_top_interests.ask": {
        "en": "Could each person share their top interests (for example beach, hiking, culture)?",
        "si": "හැම කෙනෙක්ම තම top interests කියන්න පුළුවන්ද (උදා: beach, hiking, culture)?",  # si draft, needs native review
        "mixed": "Kena kenage top interests tika kiyanna puluwanda (beach, hiking, culture)?",  # mixed draft, needs native review
    },
    "member_top_interests.confirm": {
        "en": "Just to confirm, are these member interests right: {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, මේ member interests හරිද: {value}? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, me member interests hari da: {value}? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "member_top_interests.conflict": {
        "en": "I heard different member interests. Should we use {value}? Please answer yes or no.",
        "si": "member interests ගැන වෙනස් අදහස් ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Member interests gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "vibe_phrases.ask": {
        "en": "Any words to describe the vibe you want (for example calm, scenic, fun)?",
        "si": "ඔබට අවශ්‍ය vibe එක විස්තර කරන වචන තියෙනවද (උදා: calm, scenic, fun)?",  # si draft, needs native review
        "mixed": "Vibe eka describe karana words tikak thiyenawada (calm, scenic, fun)?",  # mixed draft, needs native review
    },
    "vibe_phrases.confirm": {
        "en": "Just to confirm, are these vibe words right: {value}? Please answer yes or no.",
        "si": "තහවුරු කිරීමට, මේ vibe වචන හරිද: {value}? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Confirm karanna, me vibe words hari da: {value}? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    "vibe_phrases.conflict": {
        "en": "I heard different vibe descriptions. Should we use {value}? Please answer yes or no.",
        "si": "vibe විස්තර ගැන වෙනස් අදහස් ඇසුණා. {value} භාවිතා කරමුද? කරුණාකර ඔව්/ගැහැ ලෙස පිළිතුරු දෙන්න.",  # si draft, needs native review
        "mixed": "Vibe descriptions gana mismatch ekak thiyenawa. {value} ok da? Yes/No kiyanna.",  # mixed draft, needs native review
    },
    # Cross-field consistency templates (fixed wording, no placeholders).
    # si and mixed wording needs native review.
    "consistency_solo_group_size.conflict": {
        "en": "It is marked as a solo trip, but the group size is more than 1. How many people are travelling, or what is the correct trip type (for example friends or family)?",
        "si": "තනි සංචාරයක් ලෙස තියෙනවා, ඒත් පුද්ගලයින් ගණන 1ට වඩා වැඩි වශයෙන් තියෙනවා. සංචාරය කරන පුද්ගලයින් කී දෙනෙක්ද, නැත්නම් නිවැරදි සංචාර වර්ගය මොකක්ද (උදා: friends හෝ family)?",  # si draft, needs native review
        "mixed": "Solo trip ekak widihata thiyenawa, eth group size eka 1ta wada. Travel karana kena kiyakda, nethnam hari trip type eka mokakda (udaharanayak: friends hari family)?",  # mixed draft, needs native review
    },
    "consistency_group_size_trip_type.conflict": {
        "en": "It is marked as a friends, family or honeymoon trip, but the group size is 1. How many people are travelling, or what is the correct trip type (for example solo)?",
        "si": "මිතුරන්, පවුල හෝ හනිමූන් සංචාරයක් ලෙස තියෙනවා, ඒත් පුද්ගලයින් ගණන 1. සංචාරය කරන පුද්ගලයින් කී දෙනෙක්ද, නැත්නම් නිවැරදි සංචාර වර්ගය මොකක්ද (උදා: solo)?",  # si draft, needs native review
        "mixed": "Friends, family hari honeymoon trip ekak widihata thiyenawa, eth group size eka 1. Travel karana kena kiyakda, nethnam hari trip type eka mokakda (udaharanayak: solo)?",  # mixed draft, needs native review
    },
    "consistency_children_group_size.conflict": {
        "en": "Children are marked as travelling, but the group size is 1. Are children coming (yes or no), or how many people are travelling in total?",
        "si": "ළමයින් සමඟ යනවා ලෙස තියෙනවා, ඒත් පුද්ගලයින් ගණන 1. ළමයින් යනවාද (ඔව් හෝ ගැහැ), නැත්නම් සම්පූර්ණයෙන් සංචාරය කරන පුද්ගලයින් කී දෙනෙක්ද?",  # si draft, needs native review
        "mixed": "Lamai yana widihata thiyenawa, eth group size eka 1. Lamai inndada (ow hari naha), nethnam samppurnayen travel karana kena kiyakda?",  # mixed draft, needs native review
    },
}


def _template_suffix(reason: str) -> str:
    if reason == "conflict":
        return "conflict"
    if reason == "needs_confirmation":
        return "confirm"
    return "ask"


def template_id_for(field_name: str, reason: str) -> str:
    return f"{field_name}.{_template_suffix(reason)}"


def choose_language(messages: List[Any], config: Dict[str, Any]) -> str:
    """Pick template language from most common recent message label."""
    supported = set((config.get("questions", {}) or {}).get("supported_languages", ["en", "si", "mixed"]))
    default = str((config.get("questions", {}) or {}).get("default_language", "en"))
    if default not in supported:
        default = "en"

    counts: Dict[str, int] = {lang: 0 for lang in supported}
    for msg in messages:
        lang = getattr(msg, "language", None)
        if isinstance(lang, str):
            lang_norm = lang.strip().lower()
            if lang_norm in counts:
                counts[lang_norm] += 1
    # most common; tie -> default if tied for top, else stable order
    best = default
    best_count = counts.get(default, 0)
    for lang in ("en", "si", "mixed"):
        if lang in counts and counts[lang] > best_count:
            best = lang
            best_count = counts[lang]
    return best if best_count > 0 else default


_BOOL_WORDS = {
    "en": {True: "yes", False: "no"},
    # Sinhala/Singlish drafts, needs native review
    "si": {True: "ඔව්", False: "ගැහැ"},
    "mixed": {True: "ow", False: "naha"},
}


def format_canonical_value(value: Any, *, language: str = "en") -> str:
    """Format canonical values for templates. Never include raw chat snippets."""
    if isinstance(value, bool):
        lang = language if language in _BOOL_WORDS else "en"
        return _BOOL_WORDS[lang][bool(value)]
    if isinstance(value, (int, float)):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return ", ".join(format_canonical_value(v, language=language) for v in value)
    if isinstance(value, dict):
        # canonical compact form: key=value pairs sorted
        parts = [f"{k}={format_canonical_value(v, language=language)}" for k, v in sorted(value.items())]
        return ", ".join(parts)
    return str(value)


def render_question(
    *,
    field_name: str,
    reason: str,
    language: str,
    confirm_value: Any = None,
    question_number: int = 1,
    session_id: str = "session",
) -> Question:
    tid = template_id_for(field_name, reason)
    template = TEMPLATES.get(tid)
    if template is None:
        # fallback to a generic ask template for unknown field
        tid = "trip_type.ask" if reason not in {"needs_confirmation", "conflict"} else "trip_type.confirm"
        template = TEMPLATES[tid]
    lang = language if language in template else "en"
    text = template[lang]
    if "{value}" in text:
        text = text.replace("{value}", format_canonical_value(confirm_value, language=lang))
    qid = f"q{question_number}:{field_name}:{reason}"
    return Question(
        question_id=qid,
        field_name=field_name,
        language=lang,  # type: ignore[arg-type]
        text=text,
        template_id=tid,
        is_paraphrased=False,
    )
