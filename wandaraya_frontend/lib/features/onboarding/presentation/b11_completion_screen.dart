// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B11CompletionScreen extends StatelessWidget {
  const B11CompletionScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b11",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.xl,
        Space.pageMargin,
        Space.xl,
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
              flex: [0, 1],
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 36,
                  height: 36,
                  label: "WANDARAYA",
                ),
                TravelPanel(
                  padding: EdgeInsets.fromLTRB(
                    Space.md,
                    Space.xs,
                    Space.md,
                    Space.xs,
                  ),
                  background: AppColors.successContainer,
                  radius: Corners.full,
                  style: TypeScale.labelMd,
                  ink: AppColors.successText,
                  children: [TravelText("Setup complete")],
                ),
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
                  children: [TravelText("You’re ready, Nadeesha!")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Based on your preferences, we prepared a starting idea you can customize in a solo or group chat.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelImage(
                  "images/onboarding_tea_country.png",
                  height: 176,
                  label: "Hill Country and Southern Coast Sri Lanka",
                ),
                TravelPanel(
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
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
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.softAccent,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.aiAccentText,
                          children: [TravelText("Suggested First Trip · Demo")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("5 days · 3 travelers")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.headlineMd,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Hill Country & Southern Coast")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Colombo → Kandy → Ella (Scenic Train) → Galle → Weligama · Est. LKR 120,000 total",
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
          gap: Space.sm,
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "k02",
              control: 0,
              group: 0,
              selected: true,
              child: TravelPanel(
                horizontal: true,
                gap: Space.sm,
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
                flex: [0, 1],
                children: [
                  TravelIcon("chat", size: 20, color: AppColors.aiAccent),
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Start a trip chat")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "c01",
              control: 1,
              group: 0,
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
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.md,
                ink: AppColors.primary,
                flex: [1],
                children: [
                  TravelPanel(
                    style: TypeScale.labelLg,
                    children: [TravelText("Explore Sri Lanka first")],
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
