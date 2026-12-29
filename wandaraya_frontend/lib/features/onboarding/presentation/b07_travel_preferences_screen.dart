// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B07TravelPreferencesScreen extends StatelessWidget {
  const B07TravelPreferencesScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b07",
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
                          children: [TravelText("Step 7 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Style")],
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
                          fraction: 0.63,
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
              gap: Space.xs,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.headlineLg,
                  ink: AppColors.primary,
                  heading: true,
                  children: [TravelText("Pace, transport & stays")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Optional preferences for how you move around and where you rest.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.lg,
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
                      children: [TravelText("Daily pace")],
                    ),
                    TravelPanel(
                      columns: 3,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelButton(
                          "pick",
                          control: 2,
                          group: 1,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            background: AppColors.softAccent,
                            border: AppColors.aiAccent,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [TravelText("Relaxed")],
                          ),
                        ),
                        TravelButton(
                          "pick",
                          control: 3,
                          group: 1,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Balanced")],
                          ),
                        ),
                        TravelButton(
                          "pick",
                          control: 4,
                          group: 1,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            background: AppColors.surface,
                            border: AppColors.border,
                            radius: Corners.md,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Packed")],
                          ),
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
                      children: [TravelText("Preferred transport")],
                    ),
                    TravelPanel(
                      wrap: true,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelButton(
                          "toggle",
                          control: 5,
                          group: 2,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.md,
                              Space.xs,
                              Space.md,
                              Space.xs,
                            ),
                            background: AppColors.softAccent,
                            border: AppColors.aiAccent,
                            radius: Corners.full,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [TravelText("Scenic Train")],
                          ),
                        ),
                        TravelButton(
                          "toggle",
                          control: 6,
                          group: 2,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.md,
                              Space.xs,
                              Space.md,
                              Space.xs,
                            ),
                            background: AppColors.softAccent,
                            border: AppColors.aiAccent,
                            radius: Corners.full,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [TravelText("Private Van/Car")],
                          ),
                        ),
                        TravelButton(
                          "toggle",
                          control: 7,
                          group: 2,
                          child: TravelPanel(
                            center: true,
                            middle: true,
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
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Bus")],
                          ),
                        ),
                        TravelButton(
                          "toggle",
                          control: 8,
                          group: 2,
                          child: TravelPanel(
                            center: true,
                            middle: true,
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
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Tuk-tuk")],
                          ),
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
                      children: [TravelText("Accommodation style")],
                    ),
                    TravelPanel(
                      wrap: true,
                      gap: Space.sm,
                      stretch: true,
                      children: [
                        TravelButton(
                          "toggle",
                          control: 9,
                          group: 3,
                          selected: true,
                          child: TravelPanel(
                            center: true,
                            middle: true,
                            minHeight: Space.touchTarget,
                            padding: EdgeInsets.fromLTRB(
                              Space.md,
                              Space.xs,
                              Space.md,
                              Space.xs,
                            ),
                            background: AppColors.softAccent,
                            border: AppColors.aiAccent,
                            radius: Corners.full,
                            style: TypeScale.labelMd,
                            ink: AppColors.onSoftAccent,
                            children: [TravelText("Guesthouse / Homestay")],
                          ),
                        ),
                        TravelButton(
                          "toggle",
                          control: 10,
                          group: 3,
                          child: TravelPanel(
                            center: true,
                            middle: true,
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
                            style: TypeScale.labelMd,
                            ink: AppColors.onSurface,
                            children: [TravelText("Boutique Hotel")],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  children: [
                    TravelPanel(
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText("Accessibility or dietary needs (optional)"),
                      ],
                    ),
                    TravelField(
                      kind: "text",
                      hint: "e.g., No long steep hikes, vegetarian options",
                      initial: "No long hikes",
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        TravelPanel(
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "b08",
              control: 11,
              group: 4,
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
                    children: [TravelText("Continue")],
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
