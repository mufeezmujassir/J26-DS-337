// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class A02WelcomeScreen extends StatelessWidget {
  const A02WelcomeScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "a02",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(0, 0, 0, Space.xl),
      background: AppColors.background,
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.md,
          center: true,
          between: true,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.md,
          ),
          flex: [1, 1],
          children: [
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              center: true,
              flex: [0, 1],
              children: [
                TravelImage(
                  "brand/logo.png",
                  width: 36,
                  height: 36,
                  label: "WANDARAYA",
                ),
                TravelPanel(
                  style: TypeScale.headlineSm,
                  ink: AppColors.primary,
                  heading: true,
                  weight: FontWeight.w800,
                  children: [TravelText("WANDARAYA")],
                ),
              ],
            ),
            TravelButton(
              "a03",
              control: 0,
              group: 0,
              label: "Select language",
              child: TravelPanel(
                horizontal: true,
                gap: Space.xs,
                center: true,
                minHeight: Space.touchTarget,
                padding: EdgeInsets.fromLTRB(
                  Space.md,
                  Space.xs,
                  Space.md,
                  Space.xs,
                ),
                background: AppColors.surface,
                border: AppColors.border,
                radius: Corners.full,
                ink: AppColors.primary,
                flex: [0, 1],
                children: [
                  TravelIcon("translate", size: 18, color: AppColors.secondary),
                  TravelPanel(
                    style: TypeScale.labelMd,
                    children: [TravelText("EN / සිං")],
                  ),
                ],
              ),
            ),
          ],
        ),
        TravelPanel(
          gap: Space.xl,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            0,
            Space.pageMargin,
            0,
          ),
          children: [
            TravelPanel(
              stretch: true,
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
              children: [
                TravelImage(
                  "images/onboarding_tea_country.png",
                  height: 256,
                  label: "Misty Sri Lankan hill country tea plantations and Nine Arch Bridge in Ella",
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.all(Space.lg),
                  background: AppColors.surface,
                  border: AppColors.border,
                  side: "t",
                  flex: [2, 0],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.xs,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "location_on",
                          size: 18,
                          color: AppColors.aiAccentText,
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Ella · Hill Country")],
                        ),
                      ],
                    ),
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
                      children: [TravelText("Chat-First AI")],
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
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [
                    TravelText(
                      "Plan Sri Lanka trips together in one smart chat",
                    ),
                  ],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Chat naturally in English, සිංහල, or Singlish. WANDARAYA coordinates places, routes, budgets, and stays—and adapts when weather or plans change.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              columns: 3,
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelIcon("forum", size: 20, color: AppColors.secondary),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Solo & Group")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelIcon(
                      "route",
                      size: 20,
                      color: AppColors.aiAccentText,
                    ),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Route & LKR")],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.all(Space.md),
                  background: AppColors.surface,
                  border: AppColors.border,
                  radius: Corners.md,
                  children: [
                    TravelIcon("wb_sunny", size: 20, color: AppColors.primary),
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [TravelText("Live Replan")],
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          gap: Space.md,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.xl,
            Space.pageMargin,
            0,
          ),
          children: [
            TravelButton(
              "a03",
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
                    children: [TravelText("Get started")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "a04",
              control: 2,
              group: 1,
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
                    children: [TravelText("Sign in")],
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
