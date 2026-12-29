// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B06BudgetScreen extends StatelessWidget {
  const B06BudgetScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b06",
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
                          children: [TravelText("Step 6 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Budget")],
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
                          fraction: 0.54,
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
                  children: [TravelText("Estimated trip budget")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Set an indicative budget in LKR so route and accommodation options stay realistic.",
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
                  columns: 2,
                  gap: Space.sm,
                  stretch: true,
                  padding: EdgeInsets.all(Space.xs),
                  background: AppColors.background,
                  border: AppColors.border,
                  radius: Corners.md,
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
                        background: AppColors.primary,
                        radius: Corners.sm,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [TravelText("Total group")],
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
                        radius: Corners.sm,
                        style: TypeScale.labelMd,
                        ink: AppColors.muted,
                        children: [TravelText("Per person")],
                      ),
                    ),
                  ],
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
                          ink: AppColors.onSurface,
                          children: [TravelText("Amount (LKR)")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("≈ LKR 40,000 / person")],
                        ),
                      ],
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
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.primary,
                          children: [TravelText("LKR")],
                        ),
                        TravelField(kind: "text", hint: "", initial: "120,000"),
                      ],
                    ),
                  ],
                ),
                TravelPanel(
                  wrap: true,
                  gap: Space.sm,
                  stretch: true,
                  children: [
                    TravelButton(
                      "budget",
                      control: 4,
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
                        children: [TravelText("LKR 60,000")],
                      ),
                    ),
                    TravelButton(
                      "budget",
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
                        children: [TravelText("LKR 120,000")],
                      ),
                    ),
                    TravelButton(
                      "budget",
                      control: 6,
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
                        children: [TravelText("LKR 200,000")],
                      ),
                    ),
                  ],
                ),
                TravelPanel(
                  horizontal: true,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.md, 0, 0),
                  border: AppColors.border,
                  side: "t",
                  flex: [1, 0],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          style: TypeScale.labelLg,
                          ink: AppColors.onSurface,
                          children: [TravelText("Flexible limit")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Allow +10% if a better route fits"),
                          ],
                        ),
                      ],
                    ),
                    TravelButton(
                      "toggle",
                      control: 7,
                      group: 3,
                      label: "Flexible budget limit",
                      selected: true,
                      child: TravelPanel(
                        horizontal: true,
                        center: true,
                        end: true,
                        width: 48,
                        minHeight: 28,
                        padding: EdgeInsets.all(4),
                        background: AppColors.primary,
                        radius: Corners.full,
                        flex: [0],
                        children: [
                          TravelPanel(
                            width: 20,
                            minHeight: 20,
                            background: AppColors.surface,
                            radius: Corners.full,
                            shadow: true,
                            children: [],
                          ),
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
          stretch: true,
          padding: EdgeInsets.fromLTRB(0, Space.xl, 0, 0),
          children: [
            TravelButton(
              "b07",
              control: 8,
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
