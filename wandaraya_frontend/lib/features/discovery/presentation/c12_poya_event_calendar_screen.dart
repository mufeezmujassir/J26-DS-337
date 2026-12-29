// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C12PoyaEventCalendarScreen extends StatelessWidget {
  const C12PoyaEventCalendarScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c12",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.lg,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          horizontal: true,
                          gap: Space.xs,
                          center: true,
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.warningContainer,
                          radius: Corners.full,
                          ink: AppColors.onWarningContainer,
                          flex: [0, 1],
                          children: [
                            TravelIcon("brightness_7", size: 14),
                            TravelPanel(
                              style: TypeScale.labelSm,
                              children: [
                                TravelText("Public Holiday · Poya Day"),
                              ],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineMd,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Duruthu Full Moon Poya")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Tuesday, 13 January 2026")],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "Marks the Buddha's first visit to Sri Lanka at Kelaniya. Expect serene temple observances nationwide and modest attire requirements at sacred sites.",
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surfaceVariant,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.primary,
                      children: [TravelText("Traveler Caveats")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurfaceVariant,
                      children: [
                        TravelText(
                          "• Alcohol sales and entertainment venues are closed island-wide.",
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurfaceVariant,
                      children: [
                        TravelText(
                          "• Intercity buses and trains run on holiday schedules; allow extra buffer.",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("Source: Dept. of Official Holidays"),
                      ],
                    ),
                    TravelButton(
                      "preview",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        style: TypeScale.labelMd,
                        ink: AppColors.secondary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("View notice")],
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
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Nearby January Events")],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Thai Pongal")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("15 Jan 2026")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "Harvest festival celebrated across Jaffna, Kandy, and Hill Country tea estates. Kovils welcome respectful visitors in the morning.",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("Galle Literary Festival")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("22–25 Jan 2026")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "Talks and walking tours inside Galle Fort; expect higher boutique stay demand around the ramparts.",
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
    header: TravelPanel(
      horizontal: true,
      gap: Space.sm,
      center: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      flex: [1],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 1],
          children: [
            TravelButton(
              "back",
              control: 0,
              group: 1,
              label: "Back to Explore",
              child: TravelPanel(
                horizontal: true,
                center: true,
                middle: true,
                width: Space.touchTarget,
                minHeight: Space.touchTarget,
                radius: Corners.full,
                ink: AppColors.onSurface,
                flex: [0],
                children: [TravelIcon("arrow_back", size: 22)],
              ),
            ),
            TravelPanel(
              children: [
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Poya & Event Calendar")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("January 2026 · Sri Lanka")],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
    footer: TravelPanel(
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "k03",
          control: 2,
          group: 2,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.lg, 0, Space.lg, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Adjust my trip for Poya Day")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
