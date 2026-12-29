// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A10SessionExpiredScreen extends StatelessWidget {
  const A10SessionExpiredScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a10",
    body: TravelPanel(
      viewport: true,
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
          flex: [0],
          children: [
            TravelImage(
              "brand/logo.png",
              width: 40,
              height: 40,
              label: "WANDARAYA",
            ),
          ],
        ),
        TravelPanel(
          gap: Space.lg,
          center: true,
          stretch: true,
          padding: EdgeInsets.all(Space.xl),
          background: AppColors.surface,
          border: AppColors.border,
          radius: Corners.lg,
          shadow: true,
          children: [
            TravelPanel(
              horizontal: true,
              center: true,
              middle: true,
              width: 64,
              minHeight: 64,
              background: AppColors.warningContainer,
              radius: Corners.full,
              ink: AppColors.warningText,
              flex: [0],
              children: [TravelIcon("schedule", size: 32)],
            ),
            TravelPanel(
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Your session expired")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "For your security, you were signed out after a period of inactivity.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.softAccent,
              border: Color(0x4d19A7A0),
              radius: Corners.md,
              flex: [0, 1],
              children: [
                TravelIcon(
                  "cloud_done",
                  size: 22,
                  color: AppColors.aiAccentText,
                ),
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Draft safely preserved")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "“Hill Country & Southern Coast” (5 days · 3 travelers) and your unsent chat notes are saved locally.",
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
              padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
              children: [
                TravelButton(
                  "a04",
                  control: 0,
                  group: 0,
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
                        children: [TravelText("Sign in again")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "h02",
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
                        children: [TravelText("View cached trip offline")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ],
        ),
        TravelPanel(stretch: true, children: []),
      ],
    ),
  );
}
