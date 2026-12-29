// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B03TravelIntentScreen extends StatelessWidget {
  const B03TravelIntentScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b03",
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
                          children: [TravelText("Step 3 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Traveler type")],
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
                          fraction: 0.27,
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
                  children: [TravelText("Who is traveling?")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Helps WANDARAYA tailor room configurations, transport capacity, and group decision tools.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              columns: 2,
              gap: Space.md,
              stretch: true,
              children: [
                TravelButton(
                  "pick",
                  control: 2,
                  group: 1,
                  child: TravelPanel(
                    gap: Space.sm,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    children: [
                      TravelIcon(
                        "person",
                        size: 24,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        ink: AppColors.onSurface,
                        children: [TravelText("Solo")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 3,
                  group: 1,
                  child: TravelPanel(
                    gap: Space.sm,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    children: [
                      TravelIcon(
                        "favorite",
                        size: 24,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        ink: AppColors.onSurface,
                        children: [TravelText("Couple")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 4,
                  group: 1,
                  child: TravelPanel(
                    gap: Space.sm,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    children: [
                      TravelIcon(
                        "family_restroom",
                        size: 24,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        ink: AppColors.onSurface,
                        children: [TravelText("Family")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 5,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    gap: Space.sm,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    children: [
                      TravelPanel(
                        horizontal: true,
                        center: true,
                        between: true,
                        stretch: true,
                        flex: [0, 0],
                        children: [
                          TravelIcon(
                            "groups",
                            size: 24,
                            color: AppColors.primary,
                          ),
                          TravelIcon(
                            "check_circle",
                            size: 20,
                            color: AppColors.aiAccentText,
                            filled: true,
                          ),
                        ],
                      ),
                      TravelPanel(
                        style: TypeScale.labelLg,
                        ink: AppColors.primary,
                        children: [TravelText("Friends (3)")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 6,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    center: true,
                    between: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.lg),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [1, 0],
                    children: [
                      TravelPanel(
                        horizontal: true,
                        gap: Space.md,
                        center: true,
                        flex: [0, 1],
                        children: [
                          TravelIcon(
                            "diversity_3",
                            size: 24,
                            color: AppColors.secondary,
                          ),
                          TravelPanel(
                            style: TypeScale.labelLg,
                            ink: AppColors.onSurface,
                            children: [
                              TravelText("Larger group (4+ travelers)"),
                            ],
                          ),
                        ],
                      ),
                      TravelIcon(
                        "chevron_right",
                        size: 20,
                        color: AppColors.muted,
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.onSurface,
                  children: [TravelText("Trip purpose (optional)")],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "toggle",
                      control: 7,
                      group: 2,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(
                          Space.lg,
                          Space.sm,
                          Space.lg,
                          Space.sm,
                        ),
                        background: AppColors.softAccent,
                        border: AppColors.aiAccent,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [TravelText("Holiday & Leisure")],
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
                          Space.lg,
                          Space.sm,
                          Space.lg,
                          Space.sm,
                        ),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Weekend Escape")],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 9,
                      group: 2,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(
                          Space.lg,
                          Space.sm,
                          Space.lg,
                          Space.sm,
                        ),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Heritage & Culture")],
                      ),
                    ),
                    TravelButton(
                      "toggle",
                      control: 10,
                      group: 2,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(
                          Space.lg,
                          Space.sm,
                          Space.lg,
                          Space.sm,
                        ),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.full,
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Photography")],
                      ),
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
              "b04",
              control: 11,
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
