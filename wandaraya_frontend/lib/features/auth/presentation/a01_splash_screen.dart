// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A01SplashScreen extends StatelessWidget {
  const A01SplashScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a01",
    body: TravelPanel(
      viewport: true,
      center: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.xxl,
        Space.pageMargin,
        Space.xxl,
      ),
      background: AppColors.background,
      children: [
        TravelPanel(
          horizontal: true,
          middle: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          flex: [1],
          children: [
            TravelPanel(
              padding: EdgeInsets.fromLTRB(
                Space.md,
                Space.xs,
                Space.md,
                Space.xs,
              ),
              background: AppColors.softAccent,
              border: Color(0x3319A7A0),
              radius: Corners.full,
              style: TypeScale.labelMd,
              ink: AppColors.aiAccentText,
              children: [TravelText("Sri Lanka AI Travel Companion")],
            ),
          ],
        ),
        TravelPanel(
          gap: Space.lg,
          center: true,
          stretch: true,
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              middle: true,
              width: 128,
              minHeight: 128,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.xl,
              shadow: true,
              flex: [2],
              children: [
                TravelImage(
                  "brand/logo.png",
                  label: "WANDARAYA official logo",
                  pulse: true,
                ),
              ],
            ),
            TravelPanel(
              gap: Space.xs,
              center: true,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.displayBrand,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("WANDARAYA")],
                ),
                TravelPanel(
                  style: TypeScale.bodyLg,
                  ink: AppColors.secondary,
                  weight: FontWeight.w500,
                  children: [TravelText("Explore Sri Lanka. Intelligently.")],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          gap: Space.md,
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, 0, 0, Space.lg),
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              stretch: true,
              ink: AppColors.muted,
              flex: [0, 1],
              children: [
                TravelIcon(
                  "progress_activity",
                  size: 20,
                  color: AppColors.secondary,
                ),
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.muted,
                  children: [TravelText("Preparing your travel workspace…")],
                ),
              ],
            ),
            TravelPanel(
              width: 144,
              minHeight: 6,
              background: AppColors.border,
              radius: Corners.full,
              children: [
                TravelPanel(
                  fraction: 1 / 2,
                  minHeight: 6,
                  background: AppColors.aiAccent,
                  radius: Corners.full,
                  children: [],
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
