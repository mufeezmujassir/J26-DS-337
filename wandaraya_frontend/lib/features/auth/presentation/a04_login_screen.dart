// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A04LoginScreen extends StatelessWidget {
  const A04LoginScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a04",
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
                  width: 40,
                  height: 40,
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
                  children: [TravelText("Welcome back")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Sign in to open your trip chats, saved Sri Lankan places, and active itineraries.",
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
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Password")],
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
                      flex: [0, 2, 0],
                      children: [
                        TravelIcon("lock", size: 20, color: AppColors.muted),
                        TravelField(kind: "password", hint: "", initial: ""),
                        TravelButton(
                          "reveal",
                          control: 1,
                          group: 1,
                          label: "Toggle password visibility",
                          child: TravelPanel(
                            horizontal: true,
                            center: true,
                            middle: true,
                            width: 40,
                            minHeight: 40,
                            radius: Corners.md,
                            ink: AppColors.muted,
                            flex: [0],
                            children: [TravelIcon("visibility", size: 20)],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      minHeight: Space.touchTarget,
                      flex: [0, 1],
                      children: [
                        TravelField(
                          kind: "checkbox",
                          hint: "",
                          initial: "",
                          checked: true,
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.onSurface,
                          children: [TravelText("Remember session")],
                        ),
                      ],
                    ),
                    TravelButton(
                      "a07",
                      control: 2,
                      group: 2,
                      child: TravelPanel(
                        padding: EdgeInsets.fromLTRB(0, Space.sm, 0, Space.sm),
                        style: TypeScale.labelMd,
                        ink: AppColors.secondary,
                        children: [TravelText("Forgot password?")],
                      ),
                    ),
                  ],
                ),
                TravelButton(
                  "a09",
                  control: 3,
                  group: 3,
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
                        children: [TravelText("Sign in")],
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
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelPanel(
              style: TypeScale.bodyMd,
              ink: AppColors.muted,
              children: [
                TravelText("New to WANDARAYA?"),
                TravelButton(
                  "a05",
                  control: 4,
                  group: 4,
                  child: TravelPanel(
                    margin: EdgeInsets.fromLTRB(Space.xs, 0, 0, 0),
                    ink: AppColors.secondary,
                    weight: FontWeight.w600,
                    children: [TravelText("Create an account")],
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
