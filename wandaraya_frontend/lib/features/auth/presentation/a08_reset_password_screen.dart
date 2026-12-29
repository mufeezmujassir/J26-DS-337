// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A08ResetPasswordScreen extends StatelessWidget {
  const A08ResetPasswordScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a08",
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
                TravelPanel(width: Space.touchTarget, children: []),
                TravelImage(
                  "brand/logo.png",
                  width: 36,
                  height: 36,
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
                  children: [TravelText("Set new password")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Choose a strong password for your WANDARAYA account.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.lg,
              stretch: true,
              padding: EdgeInsets.all(Space.xl),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("New password")],
                    ),
                    TravelField(kind: "password", hint: "", initial: ""),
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
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      ink: AppColors.successText,
                      flex: [0, 1],
                      children: [
                        TravelIcon("check_circle", size: 18),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          children: [TravelText("At least 8 characters")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      ink: AppColors.successText,
                      flex: [0, 1],
                      children: [
                        TravelIcon("check_circle", size: 18),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          children: [
                            TravelText(
                              "Includes uppercase & lowercase letters",
                            ),
                          ],
                        ),
                      ],
                    ),
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      ink: AppColors.successText,
                      flex: [0, 1],
                      children: [
                        TravelIcon("check_circle", size: 18),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          children: [
                            TravelText(
                              "Includes at least one number or symbol",
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Confirm new password")],
                    ),
                    TravelField(kind: "password", hint: "", initial: ""),
                  ],
                ),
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
                        children: [TravelText("Update password")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.successContainer,
              border: Color(0x6622C55E),
              radius: Corners.lg,
              flex: [1, 1],
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  ink: AppColors.successText,
                  flex: [0, 1],
                  children: [
                    TravelIcon("verified", size: 22),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      children: [TravelText("Password updated successfully.")],
                    ),
                  ],
                ),
                TravelButton(
                  "a04",
                  control: 1,
                  group: 1,
                  child: TravelPanel(
                    style: TypeScale.labelMd,
                    ink: AppColors.primary,
                    children: [TravelText("Sign in")],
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
