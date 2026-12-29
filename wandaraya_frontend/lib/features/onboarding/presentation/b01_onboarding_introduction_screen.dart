// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B01OnboardingIntroductionScreen extends StatelessWidget {
  const B01OnboardingIntroductionScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b01",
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
              gap: Space.md,
              center: true,
              between: true,
              stretch: true,
              flex: [0, 2, 0],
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
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Step 1 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Setup")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      stretch: true,
                      minHeight: 6,
                      background: AppColors.border,
                      radius: Corners.full,
                      children: [
                        TravelPanel(
                          fraction: 0.09,
                          minHeight: 6,
                          background: AppColors.aiAccent,
                          radius: Corners.full,
                          children: [],
                        ),
                      ],
                    ),
                  ],
                ),
                TravelButton(
                  "c01",
                  control: 1,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
                    style: TypeScale.labelMd,
                    ink: AppColors.muted,
                    children: [TravelText("Skip")],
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
                TravelImage(
                  "brand/logo.png",
                  width: 40,
                  height: 40,
                  label: "WANDARAYA Assistant",
                ),
                TravelPanel(
                  gap: Space.xs,
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.aiAccentText,
                      children: [TravelText("WANDARAYA Assistant")],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "Ayubowan! Tell me how you like to travel Sri Lanka—or just type a quick note in English, සිංහල, or Singlish. You can skip any optional step.",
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
              children: [
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("How would you like to set up?")],
                ),
                TravelButton(
                  "pick",
                  control: 2,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    stretch: true,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.primary,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        center: true,
                        middle: true,
                        width: 44,
                        minHeight: 44,
                        background: AppColors.primary,
                        radius: Corners.md,
                        ink: AppColors.onPrimary,
                        flex: [0],
                        children: [TravelIcon("chat_bubble", size: 24)],
                      ),
                      TravelPanel(
                        gap: Space.xs,
                        children: [
                          TravelPanel(
                            style: TypeScale.headlineSm,
                            ink: AppColors.primary,
                            heading: true,
                            children: [TravelText("Chat naturally")],
                          ),
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.muted,
                            children: [
                              TravelText(
                                "Write or speak in your own words; I’ll extract dates, budget, and interests for you to review.",
                              ),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 3,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.md,
                    stretch: true,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        center: true,
                        middle: true,
                        width: 44,
                        minHeight: 44,
                        background: AppColors.softAccent,
                        radius: Corners.md,
                        ink: AppColors.primary,
                        flex: [0],
                        children: [TravelIcon("checklist", size: 24)],
                      ),
                      TravelPanel(
                        gap: Space.xs,
                        children: [
                          TravelPanel(
                            style: TypeScale.headlineSm,
                            ink: AppColors.onSurface,
                            heading: true,
                            children: [TravelText("Guided quick picks")],
                          ),
                          TravelPanel(
                            style: TypeScale.bodySm,
                            ink: AppColors.muted,
                            children: [
                              TravelText(
                                "Tap through travel style, interests, dates, and LKR budget in under a minute.",
                              ),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ),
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
              "b02",
              control: 4,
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
                    children: [TravelText("Start setup")],
                  ),
                ],
              ),
            ),
            TravelButton(
              "c01",
              control: 5,
              group: 2,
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
                    children: [TravelText("Skip setup and explore")],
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
