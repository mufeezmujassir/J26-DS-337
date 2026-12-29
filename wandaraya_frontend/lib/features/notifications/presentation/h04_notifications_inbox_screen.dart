// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H04NotificationsInboxScreen extends StatelessWidget {
  const H04NotificationsInboxScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h04",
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
              horizontal: true,
              gap: Space.xs,
              stretch: true,
              flex: [1, 1],
              children: [
                TravelButton(
                  "pick",
                  control: 2,
                  group: 0,
                  selected: true,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.softAccent,
                    border: AppColors.aiAccent,
                    radius: Corners.full,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSoftAccent,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("All")],
                      ),
                    ],
                  ),
                ),
                TravelButton(
                  "pick",
                  control: 3,
                  group: 0,
                  child: TravelPanel(
                    center: true,
                    middle: true,
                    minHeight: Space.touchTarget,
                    padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
                    background: AppColors.surface,
                    border: AppColors.border,
                    radius: Corners.full,
                    style: TypeScale.labelMd,
                    ink: AppColors.onSurface,
                    children: [
                      TravelPanel(
                        style: TypeScale.labelMd,
                        children: [TravelText("Unread (1)")],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.aiAccent,
              radius: Corners.lg,
              shadow: true,
              flex: [0, 2],
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  width: 40,
                  minHeight: 40,
                  background: AppColors.errorContainer,
                  radius: Corners.full,
                  ink: AppColors.errorText,
                  flex: [0],
                  children: [TravelIcon("thunderstorm", size: 20)],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.errorText,
                          children: [
                            TravelText("Weather · Hill Country & Coast"),
                          ],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("10m ago")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.onSurface,
                      children: [
                        TravelText(
                          "Day 3 Ella rain alert resolved—Plan v1.1 is now pinned in your trip chat.",
                        ),
                      ],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              horizontal: true,
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              flex: [0, 2],
              article: true,
              children: [
                TravelPanel(
                  horizontal: true,
                  center: true,
                  middle: true,
                  width: 40,
                  minHeight: 40,
                  background: AppColors.softAccent,
                  radius: Corners.full,
                  ink: AppColors.onSoftAccent,
                  flex: [0],
                  children: [TravelIcon("group", size: 20)],
                ),
                TravelPanel(
                  gap: Space.xs,
                  stretch: true,
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      between: true,
                      stretch: true,
                      flex: [1, 1],
                      children: [
                        TravelPanel(
                          style: TypeScale.labelMd,
                          ink: AppColors.primary,
                          children: [TravelText("Group · Dinithi")],
                        ),
                        TravelPanel(
                          style: TypeScale.bodySm,
                          ink: AppColors.muted,
                          children: [TravelText("1h ago")],
                        ),
                      ],
                    ),
                    TravelPanel(
                      style: TypeScale.bodyMd,
                      ink: AppColors.muted,
                      children: [
                        TravelText(
                          "Dinithi approved Halpewatte Tea Factory for Day 3 afternoon.",
                        ),
                      ],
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
      between: true,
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
      flex: [1, 1],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 1],
          children: [
            TravelButton(
              "back",
              control: 0,
              group: 1,
              label: "Back",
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
              style: TypeScale.headlineSm,
              ink: AppColors.primary,
              heading: true,
              children: [TravelText("Notifications")],
            ),
          ],
        ),
        TravelButton(
          "read",
          control: 1,
          group: 2,
          child: TravelPanel(
            center: true,
            middle: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.sm, 0, Space.sm, 0),
            radius: Corners.sm,
            style: TypeScale.labelMd,
            ink: AppColors.secondary,
            children: [
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Mark all read")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
