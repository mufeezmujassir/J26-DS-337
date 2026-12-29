// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H16ResumePlanningScreen extends StatelessWidget {
  const H16ResumePlanningScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h16",
    body: TravelPanel(
      viewport: true,
      between: true,
      stretch: true,
      background: AppColors.background,
      children: [
        TravelPanel(
          gap: Space.md,
          stretch: true,
          padding: EdgeInsets.fromLTRB(
            Space.pageMargin,
            Space.lg,
            Space.pageMargin,
            Space.lg,
          ),
          children: [
            TravelPanel(
              gap: Space.md,
              stretch: true,
              padding: EdgeInsets.all(Space.lg),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      children: [
                        TravelPanel(
                          padding: EdgeInsets.fromLTRB(
                            Space.sm,
                            Space.xs,
                            Space.sm,
                            Space.xs,
                          ),
                          background: AppColors.warningContainer,
                          radius: Corners.full,
                          style: TypeScale.labelMd,
                          ink: AppColors.warningText,
                          children: [TravelText("Step: Choose places")],
                        ),
                        TravelPanel(
                          margin: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Jaffna & Northern Islands")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [
                            TravelText("Edited yesterday · 2 travelers"),
                          ],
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
                      "k08",
                      control: 1,
                      group: 0,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Resume chat")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "remove",
                      control: 2,
                      group: 0,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.errorText,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Discard")],
                          ),
                        ],
                      ),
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
              shadow: true,
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  between: true,
                  stretch: true,
                  flex: [1],
                  children: [
                    TravelPanel(
                      children: [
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
                          ink: AppColors.onSoftAccent,
                          children: [TravelText("Step: Route options")],
                        ),
                        TravelPanel(
                          margin: EdgeInsets.fromLTRB(0, Space.sm, 0, 0),
                          style: TypeScale.headlineSm,
                          ink: AppColors.primary,
                          heading: true,
                          children: [TravelText("Yala Weekend Safari")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("Edited 4 days ago · Solo")],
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
                      "k08",
                      control: 3,
                      group: 1,
                      selected: true,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.primary,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.onPrimary,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Resume chat")],
                          ),
                        ],
                      ),
                    ),
                    TravelButton(
                      "remove",
                      control: 4,
                      group: 1,
                      child: TravelPanel(
                        center: true,
                        middle: true,
                        minHeight: Space.touchTarget,
                        padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                        background: AppColors.surface,
                        border: AppColors.border,
                        radius: Corners.md,
                        style: TypeScale.labelMd,
                        ink: AppColors.errorText,
                        children: [
                          TravelPanel(
                            style: TypeScale.labelMd,
                            children: [TravelText("Discard")],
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
      ],
    ),
    header: TravelPanel(
      horizontal: true,
      gap: Space.sm,
      center: true,
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "b",
      flex: [0, 1],
      children: [
        TravelButton(
          "back",
          control: 0,
          group: 2,
          label: "Back to My Trips",
          child: TravelPanel(
            horizontal: true,
            center: true,
            middle: true,
            width: Space.touchTarget,
            minHeight: Space.touchTarget,
            radius: Corners.full,
            ink: AppColors.onSurface,
            flex: [0],
            children: [TravelIcon("arrow_back", size: 22)],
          ),
        ),
        TravelPanel(
          children: [
            TravelPanel(
              style: TypeScale.headlineSm,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("Resume Planning")],
            ),
            TravelPanel(
              style: TypeScale.bodySm,
              ink: AppColors.muted,
              children: [TravelText("2 unfinished drafts")],
            ),
          ],
        ),
      ],
    ),
  );
}
