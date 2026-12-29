// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B10ConsentScreen extends StatelessWidget {
  const B10ConsentScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b10",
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
          gap: Space.lg,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 2, 0],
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
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Step 10 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Privacy")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      minHeight: 6,
                      background: AppColors.border,
                      radius: Corners.full,
                      children: [
                        TravelPanel(
                          fraction: 0.91,
                          minHeight: 6,
                          background: AppColors.aiAccent,
                          radius: Corners.full,
                          children: [],
                        ),
                      ],
                    ),
                  ],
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
                  children: [TravelText("Optional AI & research consent")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Core trip planning works even if you decline both options below. You can withdraw anytime in Profile.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      between: true,
                      stretch: true,
                      flex: [1, 0],
                      children: [
                        TravelPanel(
                          gap: Space.xs,
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.onSurface,
                              heading: true,
                              children: [
                                TravelText("Group vibe & mood signals"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.labelMd,
                              ink: AppColors.aiAccentText,
                              children: [
                                TravelText("Optional · Off by default"),
                              ],
                            ),
                          ],
                        ),
                        TravelButton(
                          "toggle",
                          control: 1,
                          group: 1,
                          label: "Group vibe analysis consent",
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
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Helps WANDARAYA notice group preferences and disagreements in chat. Individual emotion labels are never shown to other members.",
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
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.md,
                      between: true,
                      stretch: true,
                      flex: [1, 0],
                      children: [
                        TravelPanel(
                          gap: Space.xs,
                          children: [
                            TravelPanel(
                              style: TypeScale.headlineSm,
                              ink: AppColors.onSurface,
                              heading: true,
                              children: [
                                TravelText("Anonymized research study"),
                              ],
                            ),
                            TravelPanel(
                              style: TypeScale.labelMd,
                              ink: AppColors.muted,
                              children: [
                                TravelText("Optional · Off by default"),
                              ],
                            ),
                          ],
                        ),
                        TravelButton(
                          "toggle",
                          control: 2,
                          group: 2,
                          label: "Research participation consent",
                          child: TravelPanel(
                            horizontal: true,
                            center: true,
                            width: 48,
                            minHeight: 28,
                            padding: EdgeInsets.all(4),
                            background: AppColors.border,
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
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Contributes anonymized Sri Lankan travel planning metrics to improve multilingual recommendations. No personal identifiers are shared.",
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
              "b11",
              control: 3,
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
                    children: [TravelText("Save choices & finish")],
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
