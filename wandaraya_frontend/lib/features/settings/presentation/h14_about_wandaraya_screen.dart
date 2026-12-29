// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H14AboutWandarayaScreen extends StatelessWidget {
  const H14AboutWandarayaScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h14",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              gap: Space.sm,
              center: true,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 80,
                  height: 64,
                  label: "WANDARAYA official logo",
                ),
                TravelPanel(
                  style: TypeScale.displayBrand,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("WANDARAYA")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Explore Sri Lanka. Intelligently.")],
                ),
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.muted,
                  children: [TravelText("Prototype v3.2 · Build 2026.01")],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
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
                  stretch: true,
                  flex: [0, 1],
                  children: [
                    TravelIcon(
                      "science",
                      size: 20,
                      color: AppColors.aiAccentText,
                    ),
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSoftAccent,
                      heading: true,
                      children: [TravelText("Research Prototype Notice")],
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.onSoftAccent,
                  children: [
                    TravelText(
                      "WANDARAYA is an intelligent tourism planning research prototype for Sri Lanka. Route estimates, weather context, and stay suggestions are informational and do not process live bookings.",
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
                  style: TypeScale.labelLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Policies & Data Sources")],
                ),
                TravelPanel(
                  stretch: true,
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.lg,
                  children: [
                    TravelButton(
                      "preview",
                      control: 1,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(
                          Space.lg,
                          Space.md,
                          Space.lg,
                          Space.md,
                        ),
                        flex: [1, 0],
                        children: [
                          TravelPanel(
                            style: TypeScale.bodyMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Terms of Use")],
                          ),
                          TravelIcon(
                            "chevron_right",
                            size: 20,
                            color: AppColors.muted,
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "h10",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        between: true,
                        stretch: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(
                          Space.lg,
                          Space.md,
                          Space.lg,
                          Space.md,
                        ),
                        flex: [1, 0],
                        children: [
                          TravelPanel(
                            style: TypeScale.bodyMd,
                            ink: AppColors.onSurface,
                            children: [
                              TravelText("Privacy & Group Consent Policy"),
                            ],
                          ),
                          TravelIcon(
                            "chevron_right",
                            size: 20,
                            color: AppColors.muted,
                          ),
                        ],
                      ),
                    ),
                    TravelPanel(
                      gap: Space.xs,
                      stretch: true,
                      padding: EdgeInsets.fromLTRB(
                        Space.lg,
                        Space.md,
                        Space.lg,
                        Space.md,
                      ),
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [
                            TravelText(
                              "Sri Lanka Public Data Acknowledgements",
                            ),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText(
                              "Sri Lanka Tourism Development Authority (SLTDA), Dept. of Meteorology, and Dept. of Railways schedules.",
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
      ],
    ),
    header: TravelPanel(
      horizontal: true,
      gap: Space.sm,
      center: true,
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
      flex: [0, 1],
      children: [
        TravelButton(
          "back",
          control: 0,
          group: 1,
          label: "Back to Profile",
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
          style: TypeScale.headlineSm,
          ink: AppColors.primary,
          heading: true,
          children: [TravelText("About WANDARAYA")],
        ),
      ],
    ),
  );
}
