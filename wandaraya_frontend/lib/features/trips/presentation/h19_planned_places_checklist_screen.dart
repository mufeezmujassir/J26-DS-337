// Generated from Stitch by tool/stitch/native.cjs.
import 'package:wandaraya_frontend/design_system/travel.dart';

class H19PlannedPlacesChecklistScreen extends StatelessWidget {
  const H19PlannedPlacesChecklistScreen({super.key});
  @override
  Widget build(BuildContext context) => const TravelPage(
    "h19",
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
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Day 1 · 10 Jan (Kandy)")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, Space.xs),
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "check_circle",
                          size: 20,
                          color: AppColors.successText,
                          filled: true,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Temple of the Sacred Tooth")],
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
                      background: AppColors.successContainer,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.successText,
                      children: [TravelText("Visited")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Day 3 · 12 Jan (Ella)")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, Space.xs),
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "radio_button_unchecked",
                          size: 20,
                          color: AppColors.aiAccentText,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Halpewatte Tea Factory")],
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
                      ink: AppColors.onSoftAccent,
                      children: [TravelText("Updated")],
                    ),
                  ],
                ),
              ],
            ),
            TravelPanel(
              gap: Space.sm,
              stretch: true,
              padding: EdgeInsets.all(Space.md),
              background: AppColors.surface,
              border: AppColors.border,
              radius: Corners.lg,
              children: [
                TravelPanel(
                  style: TypeScale.labelMd,
                  ink: AppColors.secondary,
                  children: [TravelText("Day 4 · 13 Jan (Coast)")],
                ),
                TravelPanel(
                  horizontal: true,
                  gap: Space.sm,
                  center: true,
                  between: true,
                  stretch: true,
                  padding: EdgeInsets.fromLTRB(0, Space.xs, 0, Space.xs),
                  flex: [1, 1],
                  children: [
                    TravelPanel(
                      horizontal: true,
                      gap: Space.sm,
                      center: true,
                      flex: [0, 1],
                      children: [
                        TravelIcon(
                          "radio_button_unchecked",
                          size: 20,
                          color: AppColors.muted,
                        ),
                        TravelPanel(
                          style: TypeScale.bodyMd,
                          ink: AppColors.onSurface,
                          children: [TravelText("Weligama Bay & Galle Fort")],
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
                      background: AppColors.surfaceVariant,
                      radius: Corners.full,
                      style: TypeScale.labelMd,
                      ink: AppColors.onSurfaceVariant,
                      children: [TravelText("Upcoming")],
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
      flex: [2, 0],
      children: [
        TravelPanel(
          horizontal: true,
          gap: Space.sm,
          center: true,
          flex: [0, 2],
          children: [
            TravelButton(
              "back",
              control: 0,
              group: 0,
              label: "Back to Trip",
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
                  children: [TravelText("Planned Places")],
                ),
                TravelPanel(
                  style: TypeScale.bodySm,
                  ink: AppColors.muted,
                  children: [TravelText("Hill Country & Coast · v1.1")],
                ),
              ],
            ),
          ],
        ),
        TravelButton(
          "c08",
          control: 1,
          group: 1,
          selected: true,
          child: TravelPanel(
            horizontal: true,
            gap: Space.xs,
            center: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.softAccent,
            radius: Corners.full,
            style: TypeScale.labelMd,
            ink: AppColors.onSoftAccent,
            flex: [0, 1],
            children: [
              TravelIcon("map", size: 18),
              TravelPanel(
                style: TypeScale.labelMd,
                children: [TravelText("Map")],
              ),
            ],
          ),
        ),
      ],
    ),
    footer: TravelPanel(
      stretch: true,
      padding: EdgeInsets.fromLTRB(
        Space.pageMargin,
        Space.sm,
        Space.pageMargin,
        Space.sm,
      ),
      background: AppColors.surface,
      border: AppColors.border,
      side: "t",
      children: [
        TravelButton(
          "k08",
          control: 2,
          group: 2,
          selected: true,
          child: TravelPanel(
            center: true,
            middle: true,
            stretch: true,
            minHeight: Space.touchTarget,
            padding: EdgeInsets.fromLTRB(Space.md, 0, Space.md, 0),
            background: AppColors.primary,
            radius: Corners.md,
            style: TypeScale.labelLg,
            ink: AppColors.onPrimary,
            children: [
              TravelPanel(
                style: TypeScale.labelLg,
                children: [TravelText("Add or replace in chat")],
              ),
            ],
          ),
        ),
      ],
    ),
  );
}
