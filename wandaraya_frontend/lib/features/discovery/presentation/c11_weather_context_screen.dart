// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class C11WeatherContextScreen extends StatelessWidget {
  const C11WeatherContextScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "c11",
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
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      gap: Space.xs,
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Ella Ridge Forecast")],
                        ),
                        TravelPanel(
                          style: TypeScale.headlineMd,
                          ink: AppColors.primary,
                          heading: true,
                          children: [
                            TravelText("19°C – 26°C · Misty Mornings"),
                          ],
                        ),
                      ],
                    ),
                    TravelIcon(
                      "partly_cloudy_day",
                      size: 32,
                      color: AppColors.secondary,
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSurface,
                  children: [
                    TravelText(
                      "Clear visibility is expected between 06:30 and 11:30 for Nine Arch Bridge and Little Adam's Peak. Light afternoon showers are possible after 15:00.",
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.warningContainer,
                  radius: Corners.md,
                  ink: AppColors.onWarningContainer,
                  flex: [0, 1],
                  children: [
                    TravelIcon("info", size: 20),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      children: [
                        TravelText(
                          "Forecast uncertainty increases beyond 72 hours. WANDARAYA monitors updates for your trip dates.",
                        ),
                      ],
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
                  children: [TravelText("Trip Window Breakdown")],
                ),
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Sat, 10 Jan · Kandy")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.muted,
                              children: [TravelText("Warm & partly cloudy")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("28°C")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Sun, 11 Jan · Ella")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.warningText,
                              children: [TravelText("Light afternoon mist")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("23°C")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          children: [
                            TravelPanel(
                              style: TypeScale.labelLg,
                              ink: AppColors.onSurface,
                              children: [TravelText("Tue, 13 Jan · Weligama")],
                            ),
                            TravelPanel(
                              style: TypeScale.bodySm,
                              ink: AppColors.successText,
                              children: [TravelText("Sunny coastal breeze")],
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("30°C")],
                        ),
                      ],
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
                  children: [TravelText("Rain-Safe Alternatives")],
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.softAccent,
                  border: AppColors.aiAccent,
                  radius: Corners.lg,
                  article: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSoftAccent,
                          children: [
                            TravelText("Uva Halpewatte Tea Factory Tour"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.labelSm,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Indoor · 15 min")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSoftAccent,
                      children: [
                        TravelText(
                          "Covered tea processing walkthrough and tasting overlooking the valley if afternoon rain arrives in Ella.",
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
      flex: [1, 1],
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
              group: 0,
              label: "Back to destination",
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
                  children: [TravelText("Weather Context")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Ella & Kandy · 10–14 Jan")],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          horizontal: true,
          gap: Space.xs,
          center: true,
          padding: EdgeInsets.fromLTRB(Space.sm, Space.xs, Space.sm, Space.xs),
          background: AppColors.softAccent,
          border: AppColors.aiAccent,
          radius: Corners.full,
          ink: AppColors.onSoftAccent,
          flex: [1],
          children: [
            TravelPanel(
              style: TypeScale.labelSm,
              children: [TravelText("Met Dept")],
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
          control: 1,
          group: 1,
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
                children: [TravelText("Ask WANDARAYA for indoor backup")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
