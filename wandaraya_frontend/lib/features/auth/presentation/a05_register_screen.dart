// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A05RegisterScreen extends StatelessWidget {
  const A05RegisterScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a05",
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
                  children: [TravelText("Create your account")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Start solo or invite friends into a multilingual Sri Lanka trip chat.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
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
                      children: [TravelText("Full name")],
                    ),
                    TravelField(
                      kind: "text",
                      hint: "Nadeesha Silva",
                      initial: "",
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
                          hint: "nadeesha@example.com",
                          initial: "",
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
                      children: [TravelText("Password")],
                    ),
                    TravelField(
                      kind: "password",
                      hint: "At least 8 characters",
                      initial: "",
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
                      children: [TravelText("Confirm password")],
                    ),
                    TravelField(
                      kind: "password",
                      hint: "Re-enter password",
                      initial: "",
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  flex: [0, 1],
                  children: [
                    TravelField(kind: "checkbox", hint: "", initial: ""),
                    TravelPanel(
                      style: TypeScale.bodySm,
                      ink: AppColors.muted,
                      children: [
                        TravelText("I agree to the"),
                        TravelButton(
                          "h14",
                          control: 1,
                          group: 1,
                          child: TravelPanel(
                            ink: AppColors.secondary,
                            children: [TravelText("Terms of Service")],
                          ),
                        ),
                        TravelText("and"),
                        TravelButton(
                          "h10",
                          control: 2,
                          group: 1,
                          child: TravelPanel(
                            ink: AppColors.secondary,
                            children: [TravelText("Privacy Policy")],
                          ),
                        ),
                        TravelText(
                          ". Optional research & group mood insights are managed separately later.",
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "a06",
                  control: 3,
                  group: 2,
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
                        children: [TravelText("Create account")],
                      ),
                    ],
                  ),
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
              style: TypeScale.bodyMd,
              ink: AppColors.muted,
              children: [
                TravelText("Already have an account?"),
                TravelButton(
                  "a04",
                  control: 4,
                  group: 3,
                  child: TravelPanel(
                    margin: EdgeInsets.fromLTRB(Space.xs, 0, 0, 0),
                    ink: AppColors.secondary,
                    weight: FontWeight.w600,
                    children: [TravelText("Sign in")],
                  ),
                ),
              ],
            ),
          ],
        ),
      ],
    ),
  );
}
