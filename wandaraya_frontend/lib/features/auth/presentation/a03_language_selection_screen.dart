// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A03LanguageSelectionScreen extends StatelessWidget {
  const A03LanguageSelectionScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a03",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.lg,
        Space.pageMargin,
        Space.lg,
      ),
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 0, 0],
              children: [
                TravelButton(
                  "back",
                  control: 0,
                  group: 0,
                  label: "Go back",
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    middle: true,
                    width: Space.touchTarget,
                    minHeight: Space.touchTarget,
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.full,
                    ink: AppColors.onSurface,
                    flex: [0],
                    children: [TravelIcon("arrow_back", size: 22)],
                  ),
                ),
                TravelImage(
                  "brand/logo.png",
                  width: 32,
                  height: 32,
                  label: "WANDARAYA",
                ),
                TravelPanel(width: Space.touchTarget, children: []),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Choose your language")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Group members can each read and type in their preferred language in the same trip chat.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelButton(
                  "pick",
                  control: 1,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        gap: Space.xs,
                        children: [
                          TravelPanel(
                            style: TypeScale.headlineSm,
                            ink: AppColors.primary,
                            heading: true,
                            children: [TravelText("English")],
                          ),
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.onSoftAccent,
                            children: [
                              TravelText(
                                "Default display & itinerary summaries",
                              ),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "check_circle",
                        size: 24,
                        color: AppColors.aiAccentText,
                        filled: true,
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 2,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    center: true,
                    between: true,
                    stretch: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        gap: Space.xs,
                        children: [
                          TravelPanel(
                            style: TypeScale.headlineSm,
                            ink: AppColors.onSurface,
                            heading: true,
                            children: [TravelText("සිංහල (Sinhala)")],
                          ),
                          TravelPanel(
                            style: TypeScale.sinhalaBody,
                            ink: AppColors.muted,
                            children: [
                              TravelText("මගේ ගමන් සැලසුම් සහ සංවාද සිංහලෙන්"),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "radio_button_unchecked",
                        size: 24,
                        color: AppColors.border,
                      ),
                    ],
                  ),
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.md,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Auto-detect mixed Singlish")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Translates mixed Sinhala & English messages while keeping the original text",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "toggle",
                      control: 3,
                      group: 2,
                      label: "Auto-detect mixed Singlish",
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        end: true,
                        width: 48,
                        minHeight: 28,
                        padding: EdgeInsets.all(4),
                        background: AppColors.primary,
                        radius: Corners.full,
                        flex: [0],
                        children: [
                          TravelPanel(
                            width: 20,
                            minHeight: 20,
                            background: AppColors.surface,
                            radius: Corners.full,
                            shadow: true,
                            children: [],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.xs,
                  center: true,
                  stretch: true,
                  ink: AppColors.aiAccentText,
                  flex: [0, 1],
                  children: [
                    TravelIcon("translate", size: 18),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      children: [TravelText("Live Chat Preview")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.background,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.sinhalaBody,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText("“අපිට ටිකක් relax වෙන්න ඕන — Ella යමුද?”"),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Translated: “We want to relax a bit — shall we go to Ella?”",
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "a04",
              control: 4,
              group: 3,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                stretch: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(
                  Space.xl,
                  Space.md,
                  Space.xl,
                  Space.md,
                ),
                background: AppColors.primary,
                radius: Corners.md,
                ink: AppColors.onPrimary,
                flex: [1],
                children: [
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Continue")],
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    ),
  );
}
