// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class B04InterestsScreen extends StatelessWidget {
  const B04InterestsScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "b04",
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
                          children: [TravelText("Step 4 of 11")],
                        ),
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.muted,
                          children: [TravelText("Interests")],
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
                          fraction: 0.36,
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
                  children: [TravelText("What excites you in Sri Lanka?")],
                ),
                TravelPanel(
                  style: TypeScale.bodyMd,
                  ink: AppColors.muted,
                  children: [
                    TravelText(
                      "Select as many as you like. You can change these anytime in chat or profile.",
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              columns: 2,
              gap: Space.sm,
              stretch: true,
              children: [
                TravelButton(
                  "toggle",
                  control: 2,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "landscape",
                        size: 20,
                        color: AppColors.aiAccentText,
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [TravelText("Scenic Nature")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 3,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "beach_access",
                        size: 20,
                        color: AppColors.aiAccentText,
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [TravelText("Beaches & Coast")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 4,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "temple_buddhist",
                        size: 20,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Culture & Heritage")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 5,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon("pets", size: 20, color: AppColors.secondary),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Wildlife & Safari")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 6,
                  group: 1,
                  selected: true,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "restaurant",
                        size: 20,
                        color: AppColors.aiAccentText,
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSoftAccent,
                        children: [TravelText("Local Food")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 7,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "hiking",
                        size: 20,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Adventure")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 8,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon(
                        "local_cafe",
                        size: 20,
                        color: AppColors.secondary,
                      ),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Tea Estates")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "toggle",
                  control: 9,
                  group: 1,
                  child: TravelPanel(
                    horizontal: true,
                    gap: Space.sm,
                    center: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.all(Space.md),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.lg,
                    flex: [0, 1],
                    children: [
                      TravelIcon("spa", size: 20, color: AppColors.secondary),
                      TravelPanel(
                        style: TypeScale.labelMd,
                        ink: AppColors.onSurface,
                        children: [TravelText("Wellness & Ayurveda")],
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
            TravelPanel(
              center: true,
              stretch: true,
              children: [
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("3 interests selected")],
                ),
              ],
            ),
            TravelButton(
              "b05",
              control: 10,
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
