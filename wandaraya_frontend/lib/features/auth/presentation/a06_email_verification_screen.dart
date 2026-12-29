// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A06EmailVerificationScreen extends StatelessWidget {
  const A06EmailVerificationScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a06",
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
              gap: Space.md,
              stretch: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  width: 56,
                  minHeight: 56,
                  background: AppColors.softAccent,
                  border: Color(0x4d19A7A0),
                  radius: Corners.lg,
                  ink: AppColors.primary,
                  flex: [0],
                  children: [TravelIcon("mark_email_read", size: 28)],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.headlineLg,
                      ink: AppColors.primary,
                      heading: true,
                      children: [TravelText("Verify your email")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.muted,
                      children: [
                        Text.rich(
                          TextSpan(
                            children: [
                              TextSpan(
                                text: " We sent a 6-digit code and verification link to ",
                              ),
                              TextSpan(
                                text: "nadeesha@example.com",
                                style: TextStyle(
                                  fontWeight: FontWeight.w600,
                                  color: AppColors.primary,
                                ),
                              ),
                              TextSpan(text: ". "),
                            ],
                          ),
                        ),
                      ],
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
                      children: [TravelText("6-digit verification code")],
                    ),
                    TravelPanel(
                      columns: 6,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelField(kind: "text", hint: "", initial: "4"),
                        TravelField(kind: "text", hint: "", initial: "8"),
                        TravelField(kind: "text", hint: "", initial: "2"),
                        TravelField(kind: "text", hint: "•", initial: ""),
                        TravelField(kind: "text", hint: "•", initial: ""),
                        TravelField(kind: "text", hint: "•", initial: ""),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "a09",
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
                        children: [TravelText("Verify email")],
                      ),
                    ],
                  ),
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
                    TravelButton(
                      "preview",
                      control: 2,
                      group: 2,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        padding: EdgeInsets.fromLTRB(0, Space.sm, 0, Space.sm),
                        style: TypeScale.labelMd,
                        ink: AppColors.secondary,
                        children: [TravelText("Resend code (0:42)")],
                      ),
                    ),
                    TravelButton(
                      "a05",
                      control: 3,
                      group: 2,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        padding: EdgeInsets.fromLTRB(0, Space.sm, 0, Space.sm),
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        children: [TravelText("Change email")],
                      ),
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
          padding: EdgeInsets.fromLTRB(0, Space.lg, 0, 0),
          children: [
            TravelPanel(
              style: TypeScale.bodySm,
              ink: AppColors.muted,
              children: [
                TravelText(
                  "Didn’t receive it? Check your spam folder or tap the link in your email.",
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
