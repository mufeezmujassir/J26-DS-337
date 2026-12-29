// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A07ForgotPasswordScreen extends StatelessWidget {
  const A07ForgotPasswordScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a07",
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
                  children: [TravelText("Forgot password?")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Enter the email linked to your WANDARAYA account and we’ll send password reset instructions.",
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
                      children: [TravelText("Email address")],
                    ),
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      stretch: true,
                      padding: EdgeInsets.symmetric(horizontal: 12),
                      gap: 8,
                      background: AppColors.surface,
                      border: AppColors.border,
                      radius: Corners.md,
                      flex: [0, 2],
                      children: [
                        TravelIcon("mail", size: 20, color: AppColors.muted),
                        TravelField(
                          kind: "email",
                          hint: "you@example.com",
                          initial: "kasun.perera@wandaraya.lk",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "a08",
                  control: 1,
                  group: 1,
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
                        children: [TravelText("Send reset link")],
                      ),
                    ],
                  ),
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
              radius: Corners.lg,
              flex: [0, 1],
              children: [
                TravelIcon("info", size: 22, color: AppColors.aiAccentText),
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelLg,
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Check your inbox")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "If an account exists for this email address, password reset instructions have been sent.",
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
          center: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "a04",
              control: 2,
              group: 2,
              child: TravelPanel(
                style: TypeScale.labelLg,
                ink: AppColors.secondary,
                children: [TravelText("Return to Sign in")],
              ),
            ),
          ],
        ),
      ],
    ),
  );
}
